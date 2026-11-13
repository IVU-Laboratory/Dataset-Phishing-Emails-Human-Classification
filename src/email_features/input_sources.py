"""Resolve an explicit, verified email-ID to HTML-file mapping without using class labels."""

import csv
from functools import lru_cache
from pathlib import Path, PurePosixPath
import re
import zipfile

from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer

from email_features.core import CSV_DELIMITER, clean_text, flat_text


def archive(args):
    items = {}
    if args.html_zip:
        with zipfile.ZipFile(args.html_zip) as z:
            total = 0
            for f in z.infolist():
                p = PurePosixPath(f.filename)
                if p.is_absolute() or ".." in p.parts:
                    raise ValueError("Unsafe ZIP path: " + f.filename)
                if f.is_dir() or p.suffix.casefold() not in [".html", ".htm"]:
                    continue
                if f.filename in items:
                    raise ValueError("Duplicate ZIP filename")
                if f.file_size > args.max_html_bytes:
                    raise ValueError("HTML file too large")
                total += f.file_size
                if total > args.max_archive_bytes:
                    raise ValueError(
                        f"HTML archive exceeds {args.max_archive_bytes} bytes uncompressed limit"
                    )
                data = z.read(f)
                items[f.filename] = data
    elif args.html_dir:
        root = Path(args.html_dir).resolve()
        for f in sorted(root.rglob("*")):
            if f.is_file() and f.suffix.casefold() in [".html", ".htm"]:
                if not f.resolve().is_relative_to(root):
                    raise ValueError("Symlink outside source root")
                if f.stat().st_size > args.max_html_bytes:
                    raise ValueError("HTML file too large")
                items[str(f.relative_to(root))] = f.read_bytes()
    return dict(sorted(items.items()))


@lru_cache(maxsize=128)
def decode(data):
    # This study archive is UTF-8. Fail loudly rather than silently replace bytes.
    return data.decode("utf-8-sig", errors="strict")


def strip_wrapper(html_text, row, slack=150):
    # Thunderbird export in this study embeds a second complete HTML document.
    # Keep the inner original document, not its simulated mail-client chrome.
    starts = list(re.finditer(r"<!DOCTYPE\s+html[^>]*>", html_text, re.IGNORECASE))
    if len(starts) > 1 and "moz-header" in html_text[: starts[-1].start()]:
        html_text = html_text[starts[-1].start() :]
    subject = row.get("subject", "").strip()
    if not subject or ("From:" not in html_text and "Subject:" not in html_text):
        return html_text
    email = row.get("from_email", "").removeprefix("mailto:")
    # Most archive files are unrelated to a candidate row. Avoid parsing the same
    # large HTML 36x36 times when neither exact subject nor sender can match.
    from html import unescape

    probe = unescape(html_text)
    if subject not in probe and (not email or email not in probe):
        return html_text
    soup = BeautifulSoup(html_text, "html.parser")
    limit = len(subject) + len(row.get("from_name", "")) + len(row.get("from_email", "")) + slack
    # Handle both one combined div and separate From/Subject divs.
    for tag in list(soup.find_all(["div", "header"])):
        if tag.parent is None:
            continue
        text = flat_text(tag.get_text(" ", strip=True))
        is_subject = text.startswith("Subject:") and flat_text(subject) in text
        email = row.get("from_email", "").removeprefix("mailto:")
        is_from = text.startswith("From:") and (email in text if email else False)
        combined = text.startswith("From:") and "Subject:" in text and flat_text(subject) in text
        if (is_subject or is_from or combined) and len(text) < limit:
            tag.decompose()
    for row_tag in list(soup.select("tr")):
        if (
            row_tag.parent is not None
            and row_tag.select_one(".moz-header-display-name")
            and len(flat_text(row_tag.get_text(" ", strip=True))) < limit
        ):
            row_tag.decompose()
    return str(soup)


def resolve_explicit_sources(rows, args):
    items = archive(args)
    ids = [r.get("id", "") for r in rows]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Explicit HTML mapping requires unique, nonempty input id values")
    # Mapping files are not dataset CSVs and need no content column.
    with open(args.html_map, encoding="utf-8-sig", newline="") as f:
        maps = list(csv.DictReader(f, delimiter=CSV_DELIMITER))
    if not maps or not {"id", "html_file"} <= set(maps[0]):
        raise ValueError("Mapping requires id,html_file")
    if len({x["id"] for x in maps}) != len(maps) or len({x["html_file"] for x in maps}) != len(
        maps
    ):
        raise ValueError("Mapping must be one-to-one")
    mapping = {x["id"]: x["html_file"] for x in maps}
    for row in rows:
        name = mapping.get(row.get("id"))
        if name not in items:
            raise ValueError("Missing explicit HTML mapping for id " + str(row.get("id")))
        resolved = strip_wrapper(decode(items[name]), row, args.wrapper_slack_chars)
        a = flat_text(clean_text(row["content"]))
        b = flat_text(clean_text(resolved))
        if a != b:
            v = TfidfVectorizer(
                analyzer="char",
                ngram_range=(args.source_mapping_ngram_min, args.source_mapping_ngram_max),
            )
            x = v.fit_transform([a, b])
            similarity = float((x[0] @ x[1].T).toarray()[0, 0]) if a and b else 0
            if similarity < args.source_mapping_min_similarity:
                raise ValueError(
                    "Mapped HTML content differs substantially for id " + str(row.get("id"))
                )
        row["_resolved_content"] = resolved
        row["_resolved_html_file"] = name
