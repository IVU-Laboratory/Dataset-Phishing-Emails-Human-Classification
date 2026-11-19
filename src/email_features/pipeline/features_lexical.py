"""Counts of English thematic phrases; lexical occurrence is not semantic validation."""

import argparse
import json

from tqdm import tqdm

from email_features.catalog import FAMILIES, write_family
from email_features.files import RESOURCES, read_json
from email_features.html_text import all_text
from email_features.text import count_phrases, phrase_pattern

FAMILY = "Thematic lexical signals"
FIELDS = FAMILIES[FAMILY]
LEXICONS = json.loads((RESOURCES / "lexicons.json").read_text("utf-8"))["LEXICONS"]
# Field names look like 'lex_<lexicon>_count'
PATTERNS = {field: phrase_pattern(LEXICONS[field[4:-6]]) for field in FIELDS}


def compute(rows):
    results = []
    for row in tqdm(rows, desc="lexical", unit="email"):
        text = all_text(row)
        results.append({field: count_phrases(text, PATTERNS[field]) for field in FIELDS})
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with the values of the family")
    args = parser.parse_args(argv)
    rows = read_json(args.emails_json)["rows"]
    write_family(args.output_json, FAMILY, rows, compute(rows))


if __name__ == "__main__":
    main()
