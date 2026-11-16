"""Lexicon-based sentiment polarity and subjectivity for subject and visible body."""

from textblob import TextBlob
from tqdm import tqdm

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


if __name__ == "__main__":
    from email_features.family_cli import run

    run("sentiment", compute)
