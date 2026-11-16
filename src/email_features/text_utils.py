"""Plain-text helpers: tokenizing words and counting phrases. Standard library only."""

import re

WORD_RE = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", re.UNICODE)
URL_RE = re.compile(r"(?i)(?:https?://|www\.)[^\s<>\"']+")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")

NEVER_MATCHES = re.compile(r"(?!)")


def words(text):
    return WORD_RE.findall(text or "")


def flat_text(text):
    return re.sub(r"\s+", " ", text).strip()


def phrase_pattern(phrases):
    """Regex matching any of the phrases as whole words, longest alternative first, case-insensitive."""
    options = sorted(
        {phrase.casefold() for phrase in phrases}, key=lambda phrase: (-len(phrase), phrase)
    )
    if not options:
        return NEVER_MATCHES
    alternatives = "|".join(re.escape(option).replace(r"\ ", r"\s+") for option in options)
    return re.compile(r"(?<!\w)(?:" + alternatives + r")(?!\w)", re.IGNORECASE)


def count_phrases(text, pattern):
    """Number of non-overlapping matches of a `phrase_pattern` in the text."""
    return len(pattern.findall(text or ""))
