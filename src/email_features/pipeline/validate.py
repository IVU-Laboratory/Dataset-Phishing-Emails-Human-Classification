"""Write descriptive statistics of the released files, and check that counterpart pairs are reciprocal."""

import argparse
from collections import Counter
import json
from pathlib import Path

import pandas as pd

from email_features.catalog import ENTRIES, FAMILIES
from email_features.files import read_json, read_table
from email_features.semantic import FEATURES
from email_features.voting import READINGS

MISSING_MARKERS = ["", "NULL", "null", "NaN"]
DIFFICULTIES = ("easy", "medium", "hard")
TOPIC_COUNT = 6


def identical_column_groups(table):
    """Groups of columns holding exactly the same values, in order of first appearance."""
    by_column = table.T
    twins = by_column[by_column.duplicated(keep=False)]
    return [list(group.index) for _, group in twins.groupby(list(twins.columns), sort=False)]


def counterpart_pairs(table):
    """{email id: counterpart id} for the paired stimuli; every pair must be reciprocal."""
    paired = table[table["counterpart"] == "1"]
    pairs = dict(zip(paired["id"], paired["counterpart_email_id"]))
    for email_id, other in pairs.items():
        if pairs.get(other) != email_id:
            raise ValueError("Counterpart pair not reciprocal: " + email_id)
    return pairs


def phishing_legitimate_counts(table, column):
    """{value of `column`: {"phishing": n, "legitimate": n}} over the emails."""
    counts = pd.crosstab(table[column], table["phishing"]).reindex(
        columns=["1", "0"], fill_value=0
    )
    return {
        value: {"phishing": int(row["1"]), "legitimate": int(row["0"])}
        for value, row in counts.iterrows()
    }


def email_stats(table):
    """Integrity statistics of the email table."""
    fields = list(table.columns)
    blank = table.apply(lambda column: column.str.strip().isin(MISSING_MARKERS).sum())
    phishing = table["phishing"]
    class_counts = phishing.value_counts().reindex(phishing.unique())
    pairs = counterpart_pairs(table)
    return {
        "acquisition_method_counts": dict(Counter(e["acquisition_method"] for e in ENTRIES)),
        "row_count": len(table),
        "field_count": len(fields),
        "column_groups": {family: len(names) for family, names in FAMILIES.items()},
        "class_counts": {label: int(count) for label, count in class_counts.items()},
        "reciprocal_pairs": len(pairs) // 2,
        "emails_per_topic": phishing_legitimate_counts(table, "topic"),
        "emails_per_difficulty": phishing_legitimate_counts(table, "difficulty_level"),
        "constant_fields": [field for field in fields if table[field].nunique() == 1],
        "identical_value_pattern_groups": identical_column_groups(table),
        "blank_cells": int(blank.sum()),
        "total_cells": table.size,
        "fields_with_missing_values": {
            field: int(count) for field, count in blank.items() if count > 0
        },
    }


def response_stats(users, responses):
    """Statistics of the participant--email responses: sampling, repeated records and accuracy."""
    responses = responses.assign(
        phishing=responses["stimulus_phishing"].astype(int),
        classification=responses["user_classification"].astype(int),
        confidence=responses["user_confidence"].astype(int),
    )
    responses["correct"] = responses["phishing"] == responses["classification"]
    by_user = responses.groupby("user_id")
    per_class = by_user["phishing"].agg(phishing="sum", legitimate=lambda s: (s == 0).sum())
    per_difficulty = (
        responses.groupby(["user_id", "stimulus_difficulty_level"]).size().unstack(fill_value=0)
    )
    per_email = responses.groupby("email_id").size()

    difficulty_table = responses.groupby(["phishing", "stimulus_difficulty_level"]).agg(
        emails=("email_id", "nunique"),
        evaluations=("correct", "size"),
        accuracy=("correct", "mean"),
    )
    return {
        "participants": len(users),
        "participants_with_responses": int(users["user_id"].isin(responses["user_id"]).sum()),
        "confidence_range": [
            int(responses["confidence"].min()),
            int(responses["confidence"].max()),
        ],
        "responses": len(responses),
        "participants_with_all_topics": int(
            (by_user["stimulus_topic"].nunique() == TOPIC_COUNT).sum()
        ),
        "class_composition": {
            f"{int(p)} phishing / {int(l)} legitimate": int(n)
            for (p, l), n in per_class.value_counts().items()
        },
        "difficulty_composition": {
            " / ".join(f"{count} {name}" for count, name in zip(counts, DIFFICULTIES)): int(n)
            for counts, n in per_difficulty[list(DIFFICULTIES)].value_counts().items()
        },
        "evaluations_per_email": {
            "min": int(per_email.min()),
            "max": int(per_email.max()),
            "median": float(per_email.median()),
        },
        "accuracy": float(responses["correct"].mean()),
        "accuracy_by_class_and_difficulty": [
            {
                "class": "phishing" if is_phishing else "legitimate",
                "difficulty": difficulty,
                "emails": int(row["emails"]),
                "evaluations": int(row["evaluations"]),
                "accuracy": float(row["accuracy"]),
            }
            for (is_phishing, difficulty), row in difficulty_table.iterrows()
        ],
    }


def compute_stats(emails_file, users_file, responses_file, manifest):
    """Statistics of the released CSVs. `manifest` is the JSON the assemble stage wrote."""
    agreement = manifest["agreement"] or {}
    emails = read_table(emails_file)
    return {
        **email_stats(emails),
        "recorded_semantic_lenses": READINGS,
        "recorded_semantic_categories": len(FEATURES),
        "recorded_semantic_votes": len(emails) * READINGS * len(FEATURES),
        "recorded_semantic_unanimous_categories": agreement.get("unanimous"),
        "recorded_semantic_2_of_3_categories": agreement.get("two_of_three"),
        "recorded_semantic_no_majority_categories": agreement.get("no_majority"),
        **response_stats(read_table(users_file), read_table(responses_file)),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_json", help="JSON with the validation statistics")
    parser.add_argument("--emails", required=True, help="Released emails.csv")
    parser.add_argument("--users", required=True, help="Released users.csv")
    parser.add_argument(
        "--responses", required=True, help="Released users_responses_to_emails.csv"
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Interim JSON with the source hashes and vote agreement, written by assemble_emails",
    )
    args = parser.parse_args(argv)
    stats = compute_stats(args.emails, args.users, args.responses, read_json(args.manifest))
    Path(args.output_json).write_text(
        json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
