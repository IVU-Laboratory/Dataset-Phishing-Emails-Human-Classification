"""Read the study CSV and resolve each email ID to its source HTML.

Every email is mapped one-to-one to an HTML file of the archive through an explicit mapping, and
the mapped HTML must match the CSV content. The result is `data/interim/emails.json`.
"""

import argparse
from html import unescape
from pathlib import Path, PurePosixPath
import re
import zipfile

from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from tqdm import tqdm

from email_features.files import read_rows, read_table, sha256_of, write_json
from email_features.html_text import clean_text
from email_features.text import flat_text

HTML_SUFFIXES = [".html", ".htm"]


def read_archive(html_zip, html_dir, max_html_bytes, max_archive_bytes):
    """HTML files of the zip archive or directory, as {relative path: bytes}, with size limits enforced."""
    items = {}
    if html_zip:
        with zipfile.ZipFile(html_zip) as zipped:
            total = 0
            for info in zipped.infolist():
                path = PurePosixPath(info.filename)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError("Unsafe ZIP path: " + info.filename)
                if info.is_dir() or path.suffix.casefold() not in HTML_SUFFIXES:
                    continue
                if info.filename in items:
                    raise ValueError("Duplicate ZIP filename")
                if info.file_size > max_html_bytes:
                    raise ValueError("HTML file too large")
                total += info.file_size
                if total > max_archive_bytes:
                    raise ValueError(
                        f"HTML archive exceeds {max_archive_bytes} bytes uncompressed limit"
                    )
                items[info.filename] = zipped.read(info)
    else:
        root = Path(html_dir).resolve()
        for file in sorted(root.rglob("*")):
            if not (file.is_file() and file.suffix.casefold() in HTML_SUFFIXES):
                continue
            if not file.resolve().is_relative_to(root):
                raise ValueError("Symlink outside source root")
            if file.stat().st_size > max_html_bytes:
                raise ValueError("HTML file too large")
            items[str(file.relative_to(root))] = file.read_bytes()
    return dict(sorted(items.items()))


def strip_wrapper(html_text, row, slack=150):
    """Remove the simulated mail-client header that the Thunderbird export wraps around the email."""
    # The export embeds a second complete HTML document: keep the inner original one.
    starts = list(re.finditer(r"<!DOCTYPE\s+html[^>]*>", html_text, re.IGNORECASE))
    if len(starts) > 1 and "moz-header" in html_text[: starts[-1].start()]:
        html_text = html_text[starts[-1].start() :]
    subject = row.get("subject", "").strip()
    if not subject or ("From:" not in html_text and "Subject:" not in html_text):
        return html_text
    sender = row.get("from_email", "").removeprefix("mailto:")
    # Most archive files are unrelated to a candidate row: skip parsing a large HTML
    # when neither the exact subject nor the sender can match.
    probe = unescape(html_text)
    if subject not in probe and (not sender or sender not in probe):
        return html_text

    soup = BeautifulSoup(html_text, "html.parser")
    limit = len(subject) + len(row.get("from_name", "")) + len(row.get("from_email", "")) + slack
    # Handle both one combined div and separate From/Subject divs.
    for tag in list(soup.find_all(["div", "header"])):
        if tag.parent is None:
            continue
        text = flat_text(tag.get_text(" ", strip=True))
        is_subject = text.startswith("Subject:") and flat_text(subject) in text
        is_from = text.startswith("From:") and bool(sender) and sender in text
        is_combined = (
            text.startswith("From:") and "Subject:" in text and flat_text(subject) in text
        )
        if (is_subject or is_from or is_combined) and len(text) < limit:
            tag.decompose()
    for table_row in list(soup.select("tr")):
        if (
            table_row.parent is not None
            and table_row.select_one(".moz-header-display-name")
            and len(flat_text(table_row.get_text(" ", strip=True))) < limit
        ):
            table_row.decompose()
    return str(soup)


def load_mapping(path):
    """One-to-one {email id: HTML file name} from the mapping CSV."""
    table = read_table(path)
    if table.empty or not {"id", "html_file"} <= set(table.columns):
        raise ValueError("Mapping requires id,html_file")
    if not (table["id"].is_unique and table["html_file"].is_unique):
        raise ValueError("Mapping must be one-to-one")
    return dict(zip(table["id"], table["html_file"]))


def resolve_sources(rows, args):
    """Set `html` of every row to its mapped source file, checking that the HTML matches the CSV."""
    items = read_archive(args.html_zip, args.html_dir, args.max_html_bytes, args.max_archive_bytes)
    mapping = load_mapping(args.html_map)
    for row in tqdm(rows, desc="sources", unit="email"):
        name = mapping.get(row["id"])
        if name not in items:
            raise ValueError("Missing explicit HTML mapping for id " + row["id"])
        resolved = strip_wrapper(
            items[name].decode("utf-8-sig", errors="strict"), row, args.wrapper_slack_chars
        )
        csv_text = flat_text(clean_text(row["content"]))
        html_text = flat_text(clean_text(resolved))
        if csv_text != html_text:
            vectorizer = TfidfVectorizer(
                analyzer="char", ngram_range=(args.mapping_ngram_min, args.mapping_ngram_max)
            )
            matrix = vectorizer.fit_transform([csv_text, html_text])
            similarity = (
                float((matrix[0] @ matrix[1].T).toarray()[0, 0]) if csv_text and html_text else 0
            )
            if similarity < args.mapping_min_similarity:
                raise ValueError("Mapped HTML content differs substantially for id " + row["id"])
        row["html"] = resolved


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", help="Study CSV with id, subject, content and study fields")
    parser.add_argument("output_json", help="Interim JSON with the resolved email rows")
    parser.add_argument(
        "--source",
        choices=["zip", "csv"],
        required=True,
        help="Use mapped source HTMLs, or the CSV content field",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--html-zip", help="HTML archive when --source zip")
    group.add_argument("--html-dir", help="Directory of HTMLs when --source zip")
    parser.add_argument("--html-map", help="Explicit id-to-HTML mapping CSV when --source zip")
    parser.add_argument("--mapping-min-similarity", type=float, required=True)
    parser.add_argument("--mapping-ngram-min", type=int, required=True)
    parser.add_argument("--mapping-ngram-max", type=int, required=True)
    parser.add_argument(
        "--wrapper-slack-chars",
        type=int,
        required=True,
        help="Extra characters allowed when stripping an embedded mail-client header",
    )
    parser.add_argument("--max-html-bytes", type=int, required=True)
    parser.add_argument("--max-archive-bytes", type=int, required=True)
    args = parser.parse_args(argv)
    if args.source == "zip" and not ((args.html_zip or args.html_dir) and args.html_map):
        parser.error("--source zip needs --html-zip or --html-dir, and --html-map")

    rows = read_rows(args.input_csv)
    if not all(row.get("id") for row in rows) or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Every email needs a unique nonempty id")
    if "html" in rows[0]:
        raise ValueError(
            "The study CSV has an `html` column, which this stage uses for the email HTML"
        )
    if args.source == "zip":
        resolve_sources(rows, args)
    else:
        for row in rows:
            row["html"] = row["content"]
    sources = {
        "csv_sha256": sha256_of(args.input_csv),
        "html_archive_sha256": sha256_of(args.html_zip) if args.html_zip else None,
    }
    write_json(args.output_json, {"sources": sources, "rows": rows})


if __name__ == "__main__":
    main()
