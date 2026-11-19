"""English readability indices and dictionary membership-based spelling proxy."""

import argparse
import re

import cmudict
from textblob import en
from tqdm import tqdm

from email_features.catalog import write_family
from email_features.files import read_json
from email_features.html_text import clean_text
from email_features.sentences import sentences
from email_features.text import EMAIL_RE, URL_RE, words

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
PRONUNCIATIONS = cmudict.dict()


def guess_syllables(word):
    """Vowel-group estimate for words missing from the pronunciation dictionary."""
    word = re.sub("[^a-z]", "", word.casefold())
    if not word:
        return 1
    count = len(re.findall("[aeiouy]+", word))
    if len(word) > 3 and word.endswith("e") and not word.endswith(("le", "ye")):
        count -= 1
    if (
        word.endswith(("ed", "es"))
        and not word.endswith(("ted", "ded", "ses", "zes"))
        and count > 1
    ):
        count -= 1
    return max(1, count)


def syllables(word):
    """Syllable count of a word: from the pronunciation dictionary, else estimated, per hyphen-separated part."""
    count = 0
    for part in word.casefold().replace("’", "'").split("-"):
        pronunciations = PRONUNCIATIONS.get(part)
        if pronunciations:
            count += sum(phone[-1:].isdigit() for phone in pronunciations[0])
        else:
            count += guess_syllables(part)
    return max(1, count)


def measures(text):
    """Flesch reading ease, Flesch-Kincaid grade and automated readability index."""
    text_words = words(text)
    text_sentences = sentences(text)
    word_count = len(text_words)
    sentence_count = len(text_sentences)
    if not word_count or not sentence_count:
        return {name: None for name in READABILITY}
    total_syllables = sum(syllables(word) for word in text_words)
    words_per_sentence = word_count / sentence_count
    syllables_per_word = total_syllables / word_count
    tokens = sum(any(char.isalnum() for char in token) for token in text.split())
    characters = sum(char.isalnum() for char in text)
    if tokens:
        ari = 4.71 * characters / tokens + 0.5 * tokens / sentence_count - 21.43
    else:
        ari = None
    return {
        "flesch_reading_ease": 206.835 - 1.015 * words_per_sentence - 84.6 * syllables_per_word,
        "flesch_kincaid_grade": 0.39 * words_per_sentence + 11.8 * syllables_per_word - 15.59,
        "automated_readability_index": ari,
    }


def is_unknown(token):
    return not (token in PRONUNCIATIONS or en.spelling.get(token, 0) > 0)


def compute(rows):
    results = []
    for row in tqdm(rows, desc="readability", unit="email"):
        text = clean_text(row["html"])
        result = measures(text)
        without_links = URL_RE.sub(" ", EMAIL_RE.sub(" ", text))
        tokens = [
            word.casefold().replace("’", "'")
            for word in words(without_links)
            if sum(char.isalpha() for char in word) >= 3
            and not word.isupper()
            and word.casefold() not in BRANDS
        ]
        result["spelling_unknown_token_count"] = sum(is_unknown(token) for token in tokens)
        results.append(result)
    return results


FAMILY = "Readability and orthography"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with the values of the family")
    args = parser.parse_args(argv)
    rows = read_json(args.emails_json)["rows"]
    write_family(args.output_json, FAMILY, rows, compute(rows))


if __name__ == "__main__":
    main()
