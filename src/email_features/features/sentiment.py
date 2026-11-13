"""Lexicon-based sentiment polarity and subjectivity for subject and visible body."""

from textblob import TextBlob

from email_features.core import all_text


def compute(rows, cfg):
    output = []
    for row in rows:
        text = all_text(row)
        if not text:
            output.append({"sentiment_valence": None, "sentiment_subjectivity": None})
            continue
        values = TextBlob(text).sentiment
        output.append(
            {
                "sentiment_valence": float(values.polarity),
                "sentiment_subjectivity": float(values.subjectivity),
            }
        )
    return output


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.sentiment")
