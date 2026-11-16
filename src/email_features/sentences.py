"""Sentence splitting with NLTK's Punkt tokenizer."""

from nltk.tokenize.punkt import PunktParameters, PunktSentenceTokenizer

from email_features.text_utils import EMAIL_RE, URL_RE, flat_text, words

ABBREVIATIONS = {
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
DOT_PLACEHOLDER = "․"


def build_tokenizer():
    parameters = PunktParameters()
    parameters.abbrev_types = ABBREVIATIONS
    return PunktSentenceTokenizer(parameters)


TOKENIZER = build_tokenizer()


def mask_dots(match):
    return match.group().replace(".", DOT_PLACEHOLDER)


def sentences(text):
    """Sentences of the text. Layout line breaks are whitespace, not sentence boundaries,
    and dots inside URLs and addresses never end a sentence."""
    masked = URL_RE.sub(mask_dots, flat_text(text))
    masked = EMAIL_RE.sub(mask_dots, masked)
    return [
        sentence.replace(DOT_PLACEHOLDER, ".")
        for sentence in TOKENIZER.tokenize(masked)
        if words(sentence)
    ]
