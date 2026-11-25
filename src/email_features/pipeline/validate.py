"""Run the integrity checks on the released files and write the validation statistics."""

import argparse
from collections import Counter
import json
from pathlib import Path

import pandas as pd

from email_features.catalog import COLUMNS, ENTRIES, FAMILIES
from email_features.files import read_json, read_table, sha256_of
from email_features.participants import DECIMALS, METRICS, classification_metrics
from email_features.semantic import FEATURES
from email_features.voting import READINGS

MISSING_MARKERS = ["", "NULL", "null", "NaN"]
GENDERS = {"Male", "Female", "Others", "Prefer not to say"}
DIFFICULTIES = ("easy", "medium", "hard")
TOPIC_COUNT = 6
SCORE_PREFIXES = ("bfi_", "stp_", "tei_")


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
    if fields != COLUMNS:
        raise ValueError("Feature catalog and CSV are not aligned")
    if not table["id"].is_unique:
        raise ValueError("Missing or duplicate email rows")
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


def users_out_of_range(users):
    """Columns of the participant table holding a value outside the range of its question or instrument."""
    limits = {
        "age": (18, None),
        "num_hours_day_internet": (1, 24),
        "total_accuracy": (0, 1),
        "phishing_accuracy": (0, 1),
        "genuine_accuracy": (0, 1),
        "phishing_precision": (0, 1),
        "phishing_recall": (0, 1),
    }
    for column in users.columns:
        if column.startswith("bfi_"):
            limits[column] = (1, 5)
        elif column.startswith(("stp_", "tei_")):
            limits[column] = (1, 7)
    numbers = users.drop(columns=["gender"]).apply(pd.to_numeric)
    bad = [
        column
        for column, (low, high) in limits.items()
        if (numbers[column] < low).any() or (high is not None and (numbers[column] > high).any())
    ]
    if not set(users["gender"]) <= GENDERS:
        bad.append("gender")
    return bad


def participants_off_recomputed_measures(users, responses):
    """Participants whose published performance measures differ from those recomputed from the responses."""
    labels = responses.drop_duplicates("email_id").set_index("email_id")["stimulus_phishing"]
    recomputed = classification_metrics(
        responses[["user_id", "email_id", "user_classification"]], labels
    ).round(DECIMALS)
    published = users.set_index("user_id")[list(METRICS)].astype(float)
    difference = (recomputed.reindex(published.index) - published).abs()
    return int((difference > 1e-9).any(axis=1).sum())


def participants_with_changed_scores(users, source_users):
    """Participants whose psychometric scores differ from the source participant table.

    The scores are imported, not recomputed, so every bfi_, stp_ and tei_ value must be unchanged.
    The source table may hold participants that were excluded; the released ones must all be in it.
    """
    columns = [c for c in users.columns if c.startswith(SCORE_PREFIXES)]
    source = source_users.set_index("user_id")[columns]
    released = users.set_index("user_id")[columns]
    if not set(released.index) <= set(source.index):
        raise ValueError("A released participant is not in the source participant table")
    return int((source.loc[released.index] != released).any(axis=1).sum())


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

    pair = ["user_id", "email_id"]
    repeated = responses[responses.duplicated(pair, keep=False)]
    extra_rows = int(responses.duplicated(pair).sum())
    first_only = responses.drop_duplicates(pair)
    difficulty_table = responses.groupby(["phishing", "stimulus_difficulty_level"]).agg(
        emails=("email_id", "nunique"),
        evaluations=("correct", "size"),
        accuracy=("correct", "mean"),
    )
    return {
        "participants": len(users),
        "participants_with_responses": int(users["user_id"].isin(responses["user_id"]).sum()),
        "participant_ids_unique": bool(users["user_id"].is_unique),
        "response_ids_unique": bool(responses["ID"].is_unique),
        "participant_values_out_of_range": users_out_of_range(users),
        "participants_with_unmatched_performance": participants_off_recomputed_measures(
            users, responses
        ),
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
        "repeated_pairs": int(repeated.groupby(pair).ngroups),
        "repeated_extra_rows": extra_rows,
        "repeats_with_identical_answers": bool(
            (repeated.groupby(pair)[["classification", "confidence"]].nunique() == 1).all().all()
        ),
        "accuracy_all_records": float(responses["correct"].mean()),
        "accuracy_without_repeats": float(first_only["correct"].mean()),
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


def compute_stats(emails_file, users_file, responses_file, source_users_file, manifest):
    """Statistics of the released CSVs. `manifest` is the JSON the assemble stage wrote."""
    sources = manifest["sources"]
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
        "participants_with_changed_psychometric_scores": participants_with_changed_scores(
            read_table(users_file), read_table(source_users_file)
        ),
        "emails_csv_sha256": sha256_of(emails_file),
        "users_csv_sha256": sha256_of(users_file),
        "responses_csv_sha256": sha256_of(responses_file),
        "source_html_archive_sha256": sources["html_archive_sha256"],
        "source_csv_sha256": sources["csv_sha256"],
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
        "--source-users", required=True, help="Source participant table, before the pipeline"
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Interim JSON with the source hashes and vote agreement, written by assemble_emails",
    )
    args = parser.parse_args(argv)
    stats = compute_stats(
        args.emails, args.users, args.responses, args.source_users, read_json(args.manifest)
    )
    Path(args.output_json).write_text(
        json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
