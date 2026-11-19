"""Subject/body text statistics and personal-reference cues (English email stimuli)."""

import argparse
import calendar
from datetime import date
import re

from tqdm import tqdm

from email_features.catalog import write_family
from email_features.files import read_json
from email_features.html_text import clean_text
from email_features.sentences import sentences
from email_features.text import (
    EMAIL_RE,
    URL_RE,
    count_phrases,
    flat_text,
    phrase_pattern,
    words,
)

SPECIAL = set(".,!?@\\:£$€/-;*%+_")
GENERIC_NAMES = {
    "customer",
    "user",
    "team",
    "member",
    "friend",
    "sir",
    "madam",
    "there",
    "subscriber",
    "guest",
    "recipient",
    "colleague",
    "all",
    "support",
    "account",
    "valued",
    "customers",
    "everyone",
}
ACCOUNT = phrase_pattern(["account"])
BANK = phrase_pattern(["bank"])

MONTHS = {
    name.lower(): number
    for number in range(1, 13)
    for name in (calendar.month_name[number], calendar.month_abbr[number])
}
MONTHS["sept"] = 9
MONTH = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|"
    + MONTH
    + r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?|\d{1,2}(?:st|nd|rd|th)?\s+"
    + MONTH
    + r"(?:\s+\d{4})?)(?!\w)",
    re.IGNORECASE,
)
REFERENCE_CANDIDATE_RE = re.compile(r"(?<!\w)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*(?!\w)")
CURRENCY_RE = re.compile(
    r"(?:[$€£]\s*\d[\d.,]*|\b\d[\d.,]*\s*[$€£]"
    r"|\b(?:usd|eur|gbp|dollars?|euros?|pounds?)\b)",
    re.IGNORECASE,
)
SINGLE_BRACE_RE = re.compile(r"(?<!\{)\{[^{}\n]+\}(?!\})")
GREETING_RE = re.compile(r"\b(?:Dear|Hi|Hello)\s+(?:(?:Mr|Ms|Mrs|Dr)\.?\s+)?([A-Z][a-z]{1,})\b")


def valid_date(text):
    numbers = re.findall(r"\d+", text)
    month_match = re.search(MONTH, text, re.IGNORECASE)
    try:
        if month_match:
            month = MONTHS[month_match.group().lower().rstrip(".")]
            day = int(numbers[0])
            year = int(numbers[1]) if len(numbers) > 1 else 2000
        else:
            values = list(map(int, numbers))
            if len(numbers[0]) == 4:
                year, month, day = values
            else:
                day, month, year = values
                if year < 100:
                    year += 2000
        date(year, month, day)
        return True
    except (ValueError, IndexError, KeyError):
        return False


def blank_out(text, matches):
    """The text with every match replaced by spaces of the same length."""
    characters = list(text)
    for match in matches:
        characters[match.start() : match.end()] = " " * (match.end() - match.start())
    return "".join(characters)


def letters(word):
    return sum(char.isalpha() for char in word)


def compute(rows):
    results = []
    for row in tqdm(rows, desc="text", unit="email"):
        text = clean_text(row["html"])
        body = flat_text(text)
        subject = row.get("subject", "")
        body_words = words(body)
        body_sentences = sentences(text)
        upper = sum(char.isupper() for char in body)
        lower = sum(char.islower() for char in body)

        without_links = URL_RE.sub(" ", EMAIL_RE.sub(" ", body))
        dates = [match for match in DATE_RE.finditer(without_links) if valid_date(match.group())]
        without_dates = blank_out(without_links, dates)
        references = sum(
            len(token) >= 7
            and any(char.isalpha() for char in token)
            and any(char.isdigit() for char in token)
            for token in REFERENCE_CANDIDATE_RE.findall(without_dates)
        )
        greeting = GREETING_RE.search(body)
        named_greeting = int(bool(greeting) and greeting.group(1).casefold() not in GENERIC_NAMES)
        word_count = len(body_words)

        results.append(
            {
                "subject_chars": len(subject),
                "subject_words": len(words(subject)),
                "body_chars": len(body),
                "body_words": word_count,
                "sentence_count": len(body_sentences),
                "mean_sentence_words": word_count / len(body_sentences)
                if body_sentences
                else None,
                "mean_word_chars": sum(letters(word) for word in body_words) / word_count
                if word_count
                else None,
                "uppercase_ratio": upper / (upper + lower) if upper + lower else None,
                "all_caps_tokens": sum(
                    letters(word) >= 2 and word.isupper() for word in body_words
                ),
                "exclamation_count": body.count("!"),
                "question_count": body.count("?"),
                "digit_count": sum(char.isdigit() for char in body),
                "explicit_email_count": len(EMAIL_RE.findall(body)),
                "date_count": len(dates),
                "currency_count": len(CURRENCY_RE.findall(without_links)),
                "reference_count": references,
                "placeholder_single_brace_count": len(SINGLE_BRACE_RE.findall(body)),
                "named_greeting": named_greeting,
                "body_no_vowel_ratio": (
                    sum(not re.search(r"[aeiouy]", word, re.IGNORECASE) for word in body_words)
                    / word_count
                    if word_count
                    else None
                ),
                "special_chars_body": sum(char in SPECIAL or ord(char) > 127 for char in body),
                "body_account_count": count_phrases(text, ACCOUNT),
                "body_bank_count": count_phrases(text, BANK),
            }
        )
    return results


FAMILY = "Text composition, style, and references"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with the values of the family")
    args = parser.parse_args(argv)
    rows = read_json(args.emails_json)["rows"]
    write_family(args.output_json, FAMILY, rows, compute(rows))


if __name__ == "__main__":
    main()
