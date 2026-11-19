"""Lexicon-based sentiment polarity and subjectivity for subject and visible body."""

import argparse

from textblob import TextBlob
from tqdm import tqdm

from email_features.catalog import write_family
from email_features.files import read_json
from email_features.html_text import all_text


def compute(rows):
    results = []
    for row in tqdm(rows, desc="sentiment", unit="email"):
        text = all_text(row)
        if not text:
            results.append({"sentiment_valence": None, "sentiment_subjectivity": None})
            continue
        sentiment = TextBlob(text).sentiment
        results.append(
            {
                "sentiment_valence": float(sentiment.polarity),
                "sentiment_subjectivity": float(sentiment.subjectivity),
            }
        )
    return results


FAMILY = "Lexicon-based sentiment"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with the values of the family")
    args = parser.parse_args(argv)
    rows = read_json(args.emails_json)["rows"]
    write_family(args.output_json, FAMILY, rows, compute(rows))


if __name__ == "__main__":
    main()
