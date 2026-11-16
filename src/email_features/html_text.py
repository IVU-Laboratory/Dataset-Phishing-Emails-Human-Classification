"""Offline HTML parsing and visible-text extraction. Never fetches URLs or executes HTML/JS."""

from contextlib import suppress
import re
import unicodedata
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
from soupsieve import SelectorSyntaxError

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
HIDING_RULES = ["display:none", "visibility:hidden", "mso-hide:all", "opacity:0;"]
CSS_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def is_hidden(style):
    compact = re.sub(r"\s+", "", style or "").lower()
    return any(rule in compact for rule in HIDING_RULES) or compact.endswith("opacity:0")


def body_dom(markup_text, visible_only=False):
    """Parse the HTML; with `visible_only`, drop what explicit style rules hide (no full CSS cascade)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", MarkupResemblesLocatorWarning)
        soup = BeautifulSoup(markup_text or "", "html.parser")
    if not visible_only:
        return soup

    for style in soup.find_all("style"):
        css = style.get_text()
        if "@media" in css:
            continue
        for selectors, rules in CSS_RULE_RE.findall(css):
            if not is_hidden(rules):
                continue
            for selector in selectors.split(","):
                # An unsupported or malformed selector (for example a pseudo-element) ignores the rule
                with suppress(SelectorSyntaxError, NotImplementedError):
                    for node in soup.select(selector.strip()):
                        node["data-feature-hidden"] = "true"
    for tag in list(soup.find_all(True)):
        if tag.parent is None:  # already removed together with an ancestor
            continue
        hidden = (
            tag.name in SKIP
            or tag.has_attr("hidden")
            or tag.get("data-feature-hidden") == "true"
            or is_hidden(tag.get("style", ""))
        )
        if hidden:
            tag.decompose()
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    return soup


def collect_text(node, pieces):
    """Append the visible text of `node` to `pieces`, with newlines around block elements."""
    if isinstance(node, (Comment, Doctype, ProcessingInstruction, Declaration)):
        return
    if isinstance(node, NavigableString):
        pieces.append(str(node))
        return
    if not isinstance(node, Tag) or node.name in SKIP:
        return
    is_block = node.name in BLOCKS
    if is_block:
        pieces.append("\n")
    if node.name == "svg":
        pieces.append(" ".join(text.get_text() for text in node.find_all("text")))
    else:
        for child in node.children:
            collect_text(child, pieces)
    if is_block:
        pieces.append("\n")


def clean_text(markup_text):
    """Visible text of an HTML document: one line per block, whitespace collapsed."""
    soup = body_dom(markup_text, visible_only=True)
    pieces = []
    collect_text(soup.body or soup, pieces)
    text = unicodedata.normalize("NFC", "".join(pieces))
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    lines = (re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines() if line.strip())
    return "\n".join(lines)


def all_text(row):
    """Subject and visible body of an email."""
    return (row.get("subject", "") + "\n" + clean_text(row["html"])).strip()
