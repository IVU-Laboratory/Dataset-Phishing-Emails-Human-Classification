"""Compute each participant's classification performance from their responses.

The five measures are derived from the participant's own responses and the ground-truth class of
each email: overall accuracy, phishing accuracy, legitimate accuracy, phishing precision and
phishing recall. The raw participant table must not contain them; they are inserted right after
`user_id`, and the other columns pass through unchanged (the questionnaire scores were computed on
the study platform).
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


def add_metrics(users, pivot, emails):
    """The users table with the five measures computed from the responses, after `user_id`."""
    already_present = [column for column in METRICS if column in users.columns]
    if already_present:
        raise ValueError(f"The participant table already has computed measures: {already_present}")
    user_ids = users[USER_KEY].str.strip()
    answers = pd.DataFrame(
        {
            USER_KEY: pivot[USER_KEY].str.strip(),
            "email_id": pivot["email_id"].str.strip(),
            "user_classification": pivot["user_classification"],
        }
    )
    # Responses of participants that are not in the table (the excluded ones) are ignored
    answers = answers[answers[USER_KEY].isin(user_ids)]
    labels = emails.set_index(emails["id"].str.strip())["phishing"]
    metrics = classification_metrics(answers, labels)
    if set(user_ids) != set(metrics.index):
        raise ValueError("Participants and respondents differ")
    # str() of a rounded float keeps the published text, such as 1.0 and 0.5833
    text = metrics.reindex(user_ids).map(lambda value: str(round(float(value), DECIMALS)))
    result = users.copy()
    for position, column in enumerate(METRICS, start=1):
        result.insert(position, column, text[column].to_numpy())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users_csv", help="Participant table written by clean_participants")
    parser.add_argument("pivot_csv", help="Cleaned response pivot table written by clean_pivot")
    parser.add_argument("emails_csv", help="Email feature CSV written by assemble_emails")
    parser.add_argument("output_csv", help="Participant table with the computed measures")
    args = parser.parse_args(argv)
    result = add_metrics(
        read_table(args.users_csv), read_table(args.pivot_csv), read_table(args.emails_csv)
    )
    write_plain_table(args.output_csv, result)


if __name__ == "__main__":
    main()
