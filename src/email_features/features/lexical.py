"""Counts of English thematic phrases; lexical occurrence is not semantic validation."""

import json

from tqdm import tqdm

from email_features.feature_spec import FAMILIES
from email_features.html_text import all_text
from email_features.paths import RESOURCES
from email_features.text_utils import count_phrases, phrase_pattern

FIELDS = FAMILIES["Thematic lexical signals"]
LEXICONS = json.loads((RESOURCES / "lexicons.json").read_text("utf-8"))["LEXICONS"]
# Field names look like 'lex_<lexicon>_count'
PATTERNS = {field: phrase_pattern(LEXICONS[field[4:-6]]) for field in FIELDS}


def compute(rows):
    results = []
    for row in tqdm(rows, desc="lexical", unit="email"):
        text = all_text(row)
        results.append({field: count_phrases(text, PATTERNS[field]) for field in FIELDS})
    return results


if __name__ == "__main__":
    from email_features.family_cli import run

    run("lexical", compute)
