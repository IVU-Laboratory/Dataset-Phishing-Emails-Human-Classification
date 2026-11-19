"""Compute each participant's classification performance from their responses.

The five measures are derived from the participant's own evaluation records and the ground-truth
class of each email: overall accuracy, phishing accuracy, legitimate accuracy, phishing precision
and phishing recall. They are written next to the other participant columns, which pass through
unchanged (the questionnaire scores were computed on the study platform).
"""

import argparse
from pathlib import Path

from email_features.files import read_table
from email_features.participants import DECIMALS, METRICS, USER_KEY, classification_metrics


def add_metrics(users, pivot, features):
    """The users table with the five measures computed from the responses; other columns unchanged."""
    responses = pivot.assign(
        **{
            USER_KEY: pivot[USER_KEY].str.strip(),
            "email_id": pivot["email_id"].str.strip(),
        }
    )
    labels = features.set_index(features["id"].str.strip())["phishing"]
    metrics = classification_metrics(responses, labels)
    user_ids = users[USER_KEY].str.strip()
    if set(user_ids) != set(metrics.index):
        raise ValueError("Participants and respondents differ")
    # str() of a rounded float keeps the published text, such as 1.0 and 0.5833
    text = metrics.reindex(user_ids).map(lambda value: str(round(float(value), DECIMALS)))
    result = users.copy()
    for column in METRICS:
        result[column] = text[column].to_numpy()
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users_csv", help="Participant table, unique by user_id")
    parser.add_argument(
        "pivot_csv", help="Response table (one row per participant--email response)"
    )
    parser.add_argument("features_csv", help="Email feature CSV written by assemble_emails")
    parser.add_argument("output_csv", help="Participant table with the computed measures")
    args = parser.parse_args(argv)
    users = read_table(args.users_csv)
    missing = [column for column in METRICS if column not in users.columns]
    if missing:
        raise ValueError(f"The participant table lacks the columns to fill: {missing}")
    result = add_metrics(users, read_table(args.pivot_csv), read_table(args.features_csv))
    path = Path(args.output_csv)
    path.parent.mkdir(parents=True, exist_ok=True)
    # The participant file is plain UTF-8 with LF line endings and no byte-order mark
    result.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


if __name__ == "__main__":
    main()
