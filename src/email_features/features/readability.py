"""English readability indices and dictionary membership-based spelling proxy."""

from functools import lru_cache
import re

import cmudict
from textblob import en

from email_features.core import EMAIL_RE, URL_RE, clean_text, markup, sentences, words

READABILITY = ("flesch_reading_ease", "flesch_kincaid_grade", "automated_readability_index")
BRANDS = {
    "paypal",
    "linkedin",
    "instagram",
    "netflix",
    "amazon",
    "ryanair",
    "vinted",
    "zalando",
    "revolut",
    "etsy",
    "shein",
    "temu",
    "microsoft",
    "vodafone",
    "ebay",
    "dhl",
    "gls",
    "nordvpn",
    "nord",
    "google",
    "facebook",
    "nike",
    "booking",
    "warner",
    "bros",
    "zara",
}


@lru_cache(maxsize=1)
def dictionary():
    return cmudict.dict()


def fallback(w):
    w = re.sub("[^a-z]", "", w.casefold())
    if not w:
        return 1
    n = len(re.findall("[aeiouy]+", w))
    if len(w) > 3 and w.endswith("e") and not w.endswith(("le", "ye")):
        n -= 1
    if w.endswith(("ed", "es")) and not w.endswith(("ted", "ded", "ses", "zes")) and n > 1:
        n -= 1
    return max(1, n)


@lru_cache(maxsize=50000)
def syllables(word):
    pieces = word.casefold().replace("\u2019", "'").split("-")
    n = 0
    unknown = False
    for p in pieces:
        pronunciations = dictionary().get(p)
        if pronunciations:
            n += sum(x[-1:].isdigit() for x in pronunciations[0])
        else:
            n += fallback(p)
            unknown = True
    return max(1, n), unknown


def measures(text):
    w = words(text)
    s = sentences(text)
    n = len(w)
    k = len(s)
    if not n or not k:
        return {name: None for name in READABILITY}
    sy = [syllables(x) for x in w]
    total = sum(x[0] for x in sy)
    asl = n / k
    asw = total / n
    wt = sum(any(c.isalnum() for c in t) for t in text.split())
    nc = sum(c.isalnum() for c in text)
    return {
        "flesch_reading_ease": 206.835 - 1.015 * asl - 84.6 * asw,
        "flesch_kincaid_grade": 0.39 * asl + 11.8 * asw - 15.59,
        "automated_readability_index": 4.71 * nc / wt + 0.5 * wt / k - 21.43 if wt else None,
    }


def compute(rows, cfg):
    out = []
    for row in rows:
        text = clean_text(markup(row))
        result = measures(text)
        no_links = URL_RE.sub(" ", EMAIL_RE.sub(" ", text))
        tokens = [
            w.casefold().replace("\u2019", "'")
            for w in words(no_links)
            if len(w) >= 3 and not w.isupper() and w.casefold() not in BRANDS
        ]
        result["spelling_unknown_token_count"] = sum(
            not (w in dictionary() or en.spelling.get(w, 0) > 0) for w in tokens
        )
        out.append(result)
    return out


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.readability")
