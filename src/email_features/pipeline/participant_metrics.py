"""Compute each participant's classification performance from their responses.

The five measures are derived from the participant's own responses and the ground-truth class of
each email, both read from the joined responses table: overall accuracy, phishing accuracy,
legitimate accuracy, phishing precision and phishing recall. They are written next to the other
participant columns, which pass through unchanged (the questionnaire scores were computed on the
study platform).
"""

import argparse

import pandas as pd

from email_features.files import read_table, write_plain_table
from email_features.participants import (
    DECIMALS,
    METRICS,
    USER_KEY,
    classification_metrics,
)


def add_metrics(users, joined, pivot_prefix, stimulus_prefix):
    """The users table with the five measures computed from the responses; other columns unchanged."""
    answers = pd.DataFrame(
        {
            USER_KEY: joined[pivot_prefix + USER_KEY].str.strip(),
            "email_id": joined[pivot_prefix + "email_id"].str.strip(),
            "user_classification": joined[pivot_prefix + "user_classification"],
        }
    )
    labels = pd.Series(joined[stimulus_prefix + "phishing"].to_numpy(), index=answers["email_id"])
    metrics = classification_metrics(answers, labels[~labels.index.duplicated()])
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
    parser.add_argument("users_csv", help="Participant table written by clean_participants")
    parser.add_argument("responses_csv", help="Joined responses table written by join_responses")
    parser.add_argument("output_csv", help="Participant table with the computed measures")
    parser.add_argument("--pivot-prefix", required=True, help="The join_responses pivot prefix")
    parser.add_argument("--stimulus-prefix", required=True, help="The join_responses email prefix")
    args = parser.parse_args(argv)
    users = read_table(args.users_csv)
    missing = [column for column in METRICS if column not in users.columns]
    if missing:
        raise ValueError(f"The participant table lacks the columns to fill: {missing}")
    result = add_metrics(
        users, read_table(args.responses_csv), args.pivot_prefix, args.stimulus_prefix
    )
    write_plain_table(args.output_csv, result)


if __name__ == "__main__":
    main()
