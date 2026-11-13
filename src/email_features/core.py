"""Deterministic offline HTML/email utilities. Never fetch URLs or execute HTML/JS."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from email.utils import parseaddr
from functools import lru_cache
import hashlib
import html
import ipaddress
import math
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit
import warnings

from bs4 import (
    BeautifulSoup,
    Comment,
    Declaration,
    Doctype,
    MarkupResemblesLocatorWarning,
    NavigableString,
    ProcessingInstruction,
    Tag,
)
from nltk.tokenize.punkt import PunktParameters, PunktSentenceTokenizer

from email_features.paths import DATA_EXTERNAL

WORD_RE = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*", re.UNICODE)
URL_RE = re.compile(r"(?i)(?:https?://|www\.)[^\s<>\"']+")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
BLOCKS = {
    "p",
    "div",
    "li",
    "ul",
    "ol",
    "table",
    "tr",
    "td",
    "th",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "section",
    "article",
    "blockquote",
    "footer",
    "header",
    "hr",
    "br",
}
SKIP = {"head", "script", "style", "template", "noscript", "title"}
FLOAT_PRECISION = 8
CSV_DELIMITER = ","


@dataclass
class Config:
    source: str = "csv"
    html_zip: str | None = None
    html_dir: str | None = None
    html_map: str | None = None
    source_mapping_min_similarity: float = 0.80
    source_mapping_ngram_min: int = 3
    source_mapping_ngram_max: int = 5
    wrapper_slack_chars: int = 150
    max_html_bytes: int = 10_000_000
    max_archive_bytes: int = 100_000_000
    semantic_method: str = "none"
    votes_file: str | None = None
    model: str | None = None
    timeout: float = 120.0
    retries: int = 2
    max_characters: int = 30000


def read_csv(path, delimiter=CSV_DELIMITER):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        if delimiter == "auto":
            header = f.readline()
            f.seek(0)
            try:
                delimiter = csv.Sniffer().sniff(header, delimiters=";,\t").delimiter
            except csv.Error:
                delimiter = CSV_DELIMITER
        r = csv.DictReader(f, delimiter=delimiter)
        columns = r.fieldnames or []
        if not columns or len(columns) != len(set(columns)):
            raise ValueError("Missing or duplicated CSV headers")
        rows = []
        for i, row in enumerate(r, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed CSV record near line {i}")
            rows.append(dict(row))
    if not rows:
        raise ValueError("Input CSV contains no records")
    if "content" not in columns:
        raise ValueError("Required input field: content")
    return rows, columns, delimiter


def write_csv(
    path, rows, columns, delimiter=CSV_DELIMITER, overwrite=False, precision=FLOAT_PRECISION
):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite {p}; use --overwrite")
    if len(columns) != len(set(columns)):
        raise ValueError("Duplicate output headers")
    # Write exclusive unless overwrite is explicitly enabled; preserve original strings.
    with p.open("w" if overwrite else "x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, delimiter=delimiter, extrasaction="raise")
        w.writeheader()
        for row in rows:
            clean = {
                k: (round(v, precision) if isinstance(v, float) else v)
                for k, v in row.items()
                if k in columns
            }
            for k, v in clean.items():
                if isinstance(v, float) and not math.isfinite(v):
                    raise ValueError("Non-finite value: " + k)
            w.writerow(clean)


def sha256(data: bytes | str) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def markup(row):
    return row.get("_resolved_content", row.get("content", "")) or ""


def words(text):
    return WORD_RE.findall(text or "")


def _hidden(style):
    s = re.sub(r"\s+", "", style or "").lower()
    return any(
        x in s for x in ["display:none", "visibility:hidden", "mso-hide:all", "opacity:0;"]
    ) or s.endswith("opacity:0")


def body_dom(markup_text: str, visible_only=False) -> BeautifulSoup:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", MarkupResemblesLocatorWarning)
        soup = BeautifulSoup(markup_text or "", "html.parser")
    if visible_only:
        # Only explicit non-media rules: not a full browser/CSS cascade engine.
        for style in soup.find_all("style"):
            css = style.get_text()
            if "@media" in css:
                continue
            for selectors, rules in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
                if not _hidden(rules):
                    continue
                for selector in selectors.split(","):
                    try:
                        for node in soup.select(selector.strip()):
                            node["data-feature-hidden"] = "true"
                    except Exception:  # noqa: BLE001, S112
                        continue
        for tag in list(soup.find_all(True)):
            if tag.parent is None:
                continue
            if (
                tag.name in SKIP
                or tag.has_attr("hidden")
                or tag.get("data-feature-hidden") == "true"
                or _hidden(tag.get("style", ""))
            ):
                tag.decompose()
        for c in list(soup.find_all(string=lambda s: isinstance(s, Comment))):
            c.extract()
    # Select the body, if available, excluding lab headers outside the body.
    return soup


@lru_cache(maxsize=1024)
def clean_text(markup_text: str) -> str:
    soup = body_dom(markup_text, True)
    root = soup.body or soup
    pieces = []

    def visit(node):
        if isinstance(node, (Comment, Doctype, ProcessingInstruction, Declaration)):
            return
        if isinstance(node, NavigableString):
            pieces.append(str(node))
            return
        if not isinstance(node, Tag):
            return
        if node.name in SKIP:
            return
        if node.name in BLOCKS:
            pieces.append("\n")
        if node.name == "svg":
            pieces.append(" ".join(t.get_text() for t in node.find_all("text")))
        else:
            for child in node.children:
                visit(child)
        if node.name in BLOCKS:
            pieces.append("\n")

    visit(root)
    text = unicodedata.normalize("NFC", "".join(pieces))
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return "\n".join(
        re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines() if line.strip()
    )


def flat_text(text):
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=1)
def tokenizer():
    p = PunktParameters()
    p.abbrev_types = {
        "mr",
        "mrs",
        "ms",
        "dr",
        "prof",
        "inc",
        "ltd",
        "etc",
        "e.g",
        "i.e",
        "st",
        "vs",
        "no",
        "u.s",
    }
    return PunktSentenceTokenizer(p)


def sentences(text):
    # HTML layout boundaries are whitespace, not automatic sentence boundaries.
    # A final unpunctuated fragment may be returned by Punkt as one segment.
    line = flat_text(text)
    masked = URL_RE.sub(lambda m: m.group().replace(".", "\u2024"), line)
    masked = EMAIL_RE.sub(lambda m: m.group().replace(".", "\u2024"), masked)
    return [s.replace("\u2024", ".") for s in tokenizer().tokenize(masked) if words(s)]


def phrase_hits(text, phrases):
    # Longest alternative first; one occurrence cannot be counted twice within a lexicon.
    options = sorted({x.casefold() for x in phrases}, key=lambda x: (-len(x), x))
    if not options:
        return []
    rg = re.compile(
        r"(?<!\w)(?:"
        + "|".join(re.escape(x).replace(r"\ ", r"\s+") for x in options)
        + r")(?!\w)",
        re.IGNORECASE,
    )
    return [m.group(0) for m in rg.finditer(text or "")]


def count_phrases(text, phrases):
    return len(phrase_hits(text, phrases))


def all_text(row):
    return (row.get("subject", "") + "\n" + clean_text(markup(row))).strip()


def is_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def idna_host(host):
    h = (host or "").strip().rstrip(".").lower()
    if is_ip(h):
        return h.strip("[]")
    try:
        return h.encode("idna").decode("ascii")
    except UnicodeError:
        return ""


@lru_cache(maxsize=1)
def suffix_rules():
    exact = set()
    wild = set()
    exc = set()
    for line in (DATA_EXTERNAL / "public_suffix_list.dat").read_text("utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("//"):
            continue
        target = exc if s.startswith("!") else wild if s.startswith("*.") else exact
        target.add(idna_host(s.lstrip("!").removeprefix("*.")))
    return exact, wild, exc


@lru_cache(maxsize=10000)
def domain_parts(host):
    h = idna_host(host)
    if not h or is_ip(h):
        return {
            "host": h,
            "registered": h,
            "suffix": "",
            "subdomain": "",
            "known": False,
            "ip": is_ip(h) if h else False,
        }
    labs = h.split(".")
    exact, wild, exc = suffix_rules()
    best = 1
    known = False
    for i in range(len(labs)):
        tail = ".".join(labs[i:])
        n = len(labs) - i
        if tail in exc:
            best = n - 1
            known = True
            break
        if tail in exact and n >= best:
            best = n
            known = True
        if i > 0 and tail in wild and n + 1 >= best:
            best = n + 1
            known = True
    suffix = ".".join(labs[-best:])
    registered = ".".join(labs[-best - 1 :]) if len(labs) > best else ""
    sub = ".".join(labs[: -best - 1]) if registered else ""
    return {
        "host": h,
        "registered": registered,
        "suffix": suffix,
        "subdomain": sub,
        "known": known,
        "ip": False,
    }


def sender_host(value):
    address = parseaddr((value or "").strip().removeprefix("mailto:"))[1]
    return idna_host(address.rsplit("@", 1)[1]) if "@" in address else ""


def parse_web_url(raw, allow_bare=False):
    """Return components without changing href punctuation or inventing a known scheme."""
    raw = html.unescape(str(raw or "")).strip()
    if not raw:
        return None
    implicit = False
    candidate = raw
    if raw.startswith("//"):
        candidate = "https:" + raw
        implicit = True
    elif (
        raw.lower().startswith("www.")
        or allow_bare
        and re.match(r"(?i)^(?:[a-z0-9-]+\.)+[a-z]{2,63}(?:[/:?#]|$)", raw)
    ):
        candidate = "https://" + raw
        implicit = True
    if not re.match(r"^https?://", candidate, re.IGNORECASE):
        return None
    if any(c.isspace() or ord(c) < 32 for c in candidate):
        return None
    try:
        p = urlsplit(candidate)
        h = idna_host(p.hostname or "")
        port = p.port
    except (ValueError, UnicodeError):
        return None
    if not h or (not is_ip(h) and not re.fullmatch(r"[a-z0-9.-]+", h)):
        return None
    if not is_ip(h) and any(
        not label or label.startswith("-") or label.endswith("-") for label in h.split(".")
    ):
        return None
    return {
        "raw": raw,
        "parsed": p,
        "host": h,
        "port": port,
        "scheme": None if implicit else p.scheme.lower(),
        "implicit_scheme": implicit,
        **domain_parts(h),
    }


def trim_text_url(raw):
    s = raw.rstrip(".,;:!?")
    for a, b in [("(", ")"), ("[", "]"), ("{", "}")]:
        while s.endswith(b) and s.count(b) > s.count(a):
            s = s[:-1]
    return s


def links_in_html(text):
    soup = body_dom(text, True)
    root = soup.body or soup
    links = []
    anchors = list(root.find_all("a", href=True))
    for anchor in anchors:
        u = parse_web_url(anchor.get("href"))
        if u:
            links.append({**u, "visible": flat_text(clean_text(str(anchor))), "kind": "anchor"})
    # Separate passes: malformed nested anchors must not invalidate descendants
    # while still reading their href attributes.
    for anchor in anchors:
        if anchor.parent is not None:
            anchor.decompose()
    for match in URL_RE.finditer(clean_text(str(root))):
        raw = trim_text_url(match.group())
        u = parse_web_url(raw)
        if u:
            links.append({**u, "visible": raw, "kind": "text"})
    return links


def comparable_display(link):
    if link["kind"] != "anchor":
        return None
    return parse_web_url(link["visible"], allow_bare=True)


def normalized_url_key(u, ignore_scheme=False):
    p = u["parsed"]
    port = u["port"]
    scheme = u["scheme"]
    if (scheme == "https" and port == 443) or (scheme == "http" and port == 80):
        port = None
    return (None if ignore_scheme else scheme, u["host"], port, p.path or "/", p.query, p.fragment)
