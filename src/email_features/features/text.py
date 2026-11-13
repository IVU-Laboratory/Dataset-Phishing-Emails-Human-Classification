"""Subject/body text statistics and personal-reference cues (English email stimuli)."""

import calendar
from datetime import date
import re

from email_features.core import (
    EMAIL_RE,
    URL_RE,
    clean_text,
    count_phrases,
    flat_text,
    markup,
    sentences,
    words,
)
from email_features.feature_spec import FAMILIES

TEXT_FIELDS = FAMILIES["Text composition, style, and references"][:18]
MEASURES = [
    "subject_chars",
    "subject_words",
    "body_chars",
    "body_words",
    "sentence_count",
    "mean_sentence_words",
    "mean_word_chars",
    "uppercase_ratio",
    "all_caps_tokens",
    "exclamation_count",
    "question_count",
    "digit_count",
    "explicit_email_count",
    "date_count",
    "currency_count",
    "reference_count",
    "placeholder_count",
    "named_greeting",
    "personal_detail_count",
    "placeholder_single_brace_count",
]
SPECIAL = set(".,!?@\\:\u00a3$\u20ac/-;*%+_")

MONTHS = {
    name.lower(): i
    for i in range(1, 13)
    for name in (calendar.month_name[i], calendar.month_abbr[i])
}
MONTHS["sept"] = 9
MO = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|"
    + MO
    + r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?|\d{1,2}(?:st|nd|rd|th)?\s+"
    + MO
    + r"(?:\s+\d{4})?)(?!\w)",
    re.IGNORECASE,
)


def valid_date(s):
    nums = re.findall(r"\d+", s)
    mo = re.search(MO, s, re.IGNORECASE)
    try:
        if mo:
            month = MONTHS[mo.group().lower().rstrip(".")]
            day = int(nums[0])
            year = int(nums[1]) if len(nums) > 1 else 2000
        else:
            n = list(map(int, nums))
            if len(nums[0]) == 4:
                year, month, day = n
            else:
                day, month, year = n
                if year < 100:
                    year += 2000
        date(year, month, day)
        return True
    except (ValueError, IndexError, KeyError):
        return False


def compute(rows, args):
    out = []
    for row in rows:
        text = clean_text(markup(row))
        body = flat_text(text)
        subject = row.get("subject", "")
        w = words(body)
        ss = sentences(text)
        up = sum(c.isupper() for c in body)
        lo = sum(c.islower() for c in body)
        without = URL_RE.sub(" ", EMAIL_RE.sub(" ", body))
        dates = [m for m in DATE_RE.finditer(without) if valid_date(m.group())]
        chars = list(without)
        for m in dates:
            chars[m.start() : m.end()] = " " * (m.end() - m.start())
        no_dates = "".join(chars)
        refs = sum(
            len(s) >= 7 and any(c.isalpha() for c in s) and any(c.isdigit() for c in s)
            for s in re.findall(r"(?<!\w)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*(?!\w)", no_dates)
        )
        currency = len(
            re.findall(
                r"(?:[$\u20ac\u00a3]\s*\d[\d.,]*|\b\d[\d.,]*\s*[$\u20ac\u00a3]|\b(?:usd|eur|gbp|dollars?|euros?|pounds?)\b)",
                without,
                re.IGNORECASE,
            )
        )
        em = len(EMAIL_RE.findall(body))
        ph = len(re.findall(r"\{\{[^{}\n]+\}\}", body))
        match = re.search(
            r"\b(?:Dear|Hi|Hello)\s+(?:(?:Mr|Ms|Mrs|Dr)\.?\s+)?([A-Z][a-z]{1,})\b", body
        )
        generic = {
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
        greeting = int(bool(match) and match.group(1).casefold() not in generic)
        vals = [
            len(subject),
            len(words(subject)),
            len(body),
            len(w),
            len(ss),
            len(w) / len(ss) if ss else None,
            sum(sum(c.isalpha() for c in x) for x in w) / len(w) if w else None,
            up / (up + lo) if up + lo else None,
            sum(sum(c.isalpha() for c in x) >= 2 and x.isupper() for x in w),
            body.count("!"),
            body.count("?"),
            sum(c.isdigit() for c in body),
            em,
            len(dates),
            currency,
            refs,
            ph,
            greeting,
            em + len(dates) + currency + refs + ph + greeting,
            len(re.findall(r"(?<!\{)\{[^{}\n]+\}(?!\})", body)),
        ]
        all_fields = dict(zip(MEASURES, vals))
        chosen = {name: all_fields[name] for name in TEXT_FIELDS}
        chosen.update(
            {
                "body_no_vowel_ratio": sum(
                    not re.search(r"[aeiouy]", token, re.IGNORECASE) for token in w
                )
                / len(w)
                if w
                else None,
                "special_chars_body": sum(
                    char in SPECIAL or ord(char) > 127 for char in flat_text(text)
                ),
                "body_account_count": count_phrases(text, ["account"]),
                "body_bank_count": count_phrases(text, ["bank"]),
            }
        )
        out.append(chosen)
    return out


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.text")
