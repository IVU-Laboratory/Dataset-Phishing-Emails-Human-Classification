"""Resolve an explicit, verified email-ID to HTML-file mapping without using class labels."""

from html import unescape
from pathlib import Path, PurePosixPath
import re
import zipfile

from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from tqdm import tqdm

from email_features.html_text import clean_text
from email_features.tables import read_table
from email_features.text_utils import flat_text

HTML_SUFFIXES = [".html", ".htm"]


def archive(config):
    """HTML files of the zip archive or directory, as {relative path: bytes}, with size limits enforced."""
    items = {}
    if config.html_zip:
        with zipfile.ZipFile(config.html_zip) as zipped:
            total = 0
            for info in zipped.infolist():
                path = PurePosixPath(info.filename)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError("Unsafe ZIP path: " + info.filename)
                if info.is_dir() or path.suffix.casefold() not in HTML_SUFFIXES:
                    continue
                if info.filename in items:
                    raise ValueError("Duplicate ZIP filename")
                if info.file_size > config.max_html_bytes:
                    raise ValueError("HTML file too large")
                total += info.file_size
                if total > config.max_archive_bytes:
                    raise ValueError(
                        f"HTML archive exceeds {config.max_archive_bytes} bytes uncompressed limit"
                    )
                items[info.filename] = zipped.read(info)
    elif config.html_dir:
        root = Path(config.html_dir).resolve()
        for file in sorted(root.rglob("*")):
            if not (file.is_file() and file.suffix.casefold() in HTML_SUFFIXES):
                continue
            if not file.resolve().is_relative_to(root):
                raise ValueError("Symlink outside source root")
            if file.stat().st_size > config.max_html_bytes:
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


def resolve_explicit_sources(rows, config):
    """Set `html` of every row to its mapped source file, checking that the HTML matches the CSV."""
    items = archive(config)
    ids = [row.get("id", "") for row in rows]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Explicit HTML mapping requires unique, nonempty input id values")
    mapping = load_mapping(config.html_map)
    for row in tqdm(rows, desc="sources", unit="email"):
        name = mapping.get(row.get("id"))
        if name not in items:
            raise ValueError("Missing explicit HTML mapping for id " + str(row.get("id")))
        resolved = strip_wrapper(
            items[name].decode("utf-8-sig", errors="strict"), row, config.wrapper_slack_chars
        )
        csv_text = flat_text(clean_text(row["content"]))
        html_text = flat_text(clean_text(resolved))
        if csv_text != html_text:
            vectorizer = TfidfVectorizer(
                analyzer="char",
                ngram_range=(config.source_mapping_ngram_min, config.source_mapping_ngram_max),
            )
            matrix = vectorizer.fit_transform([csv_text, html_text])
            similarity = (
                float((matrix[0] @ matrix[1].T).toarray()[0, 0]) if csv_text and html_text else 0
            )
            if similarity < config.source_mapping_min_similarity:
                raise ValueError(
                    "Mapped HTML content differs substantially for id " + str(row.get("id"))
                )
        row["html"] = resolved
