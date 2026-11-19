"""Stage `participant_metrics`: compute each participant's classification performance from their responses.

The five measures are derived from the participant's own evaluation records and the ground-truth
class of each email: overall accuracy, phishing accuracy, legitimate accuracy, phishing precision
and phishing recall. They are written next to the other participant columns, which pass through
unchanged (the questionnaire scores were computed on the study platform).
"""

import argparse
from pathlib import Path

import pandas as pd

from email_features.tables import read_table

METRICS = (
    "total_accuracy",
    "phishing_accuracy",
    "genuine_accuracy",
    "phishing_precision",
    "phishing_recall",
)
DECIMALS = 4
USER_KEY = "user_id"


def classification_metrics(responses, labels):
    """The five measures per participant, as floats.

    `responses` has `user_id`, `email_id` and `user_classification` (1: phishing, 0: legitimate);
    `labels` maps an email id to its ground-truth class. A measure whose denominator is zero
    (for example the precision of a participant who never answered phishing) is an error.
    """
    unknown = set(responses["email_id"]) - set(labels.index)
    if unknown:
        raise ValueError(f"Responses refer to unknown emails: {sorted(unknown)}")
    phishing = responses["email_id"].map(labels) == "1"
    answered_phishing = responses["user_classification"] == "1"
    counts = pd.DataFrame(
        {
            "responses": True,
            "correct": phishing == answered_phishing,
            "phishing": phishing,
            "legitimate": ~phishing,
            "answered_phishing": answered_phishing,
            "true_positive": phishing & answered_phishing,
            "true_negative": ~phishing & ~answered_phishing,
        }
    )
    counts = counts.groupby(responses[USER_KEY]).sum()
    if (counts[["phishing", "legitimate", "answered_phishing"]] == 0).any().any():
        raise ValueError(
            "A participant has no phishing, legitimate or phishing-classified response"
        )
    return pd.DataFrame(
        {
            "total_accuracy": counts["correct"] / counts["responses"],
            "phishing_accuracy": counts["true_positive"] / counts["phishing"],
            "genuine_accuracy": counts["true_negative"] / counts["legitimate"],
            "phishing_precision": counts["true_positive"] / counts["answered_phishing"],
            "phishing_recall": counts["true_positive"] / counts["phishing"],
        }
    )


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
    parser.add_argument("features_csv", help="Email feature CSV written by the assemble stage")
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
