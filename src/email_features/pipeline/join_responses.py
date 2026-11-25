"""Join the response pivot table with the users table and the email features.

The pivot table (one row per response) is the base of the join: the matching user row and
email-feature row are attached to each pivot row. A pivot row whose `user_id` is blank or not in the
users table is dropped with a warning (this removes the responses of excluded participants). An
unmatched or blank `email_id` stops the stage. Joins are many-to-one on string keys.
"""

import argparse
import json
from pathlib import Path
import sys

import pandas as pd

from email_features.files import read_table, write_table

PIVOT_ID = "ID"
USER_KEY = "user_id"
EMAIL_KEY = "email_id"
FEATURES_KEY = "id"


def verify_keys(features, responses, *, email_key="id", response_key="email_id"):
    """Check that the lookup keys are unique and report how many response keys match them."""
    if features.empty:
        raise ValueError("Feature dataset is empty")
    if email_key not in features.columns:
        raise ValueError("Missing email key: " + email_key)
    if not responses.empty and response_key not in responses.columns:
        raise ValueError("Missing response key: " + response_key)
    ids = features[email_key].str.strip()
    if (ids == "").any() or ids.duplicated().any():
        raise ValueError(f"Lookup keys ({email_key}) must be unique and nonempty")
    foreign = responses[response_key].str.strip()
    blank = foreign == ""
    matched = foreign.isin(ids)
    unmatched = ~blank & ~matched
    return {
        "lookup_rows": len(ids),
        "response_rows": len(foreign),
        "matched_response_rows": int(matched.sum()),
        "unmatched_response_rows": int(unmatched.sum()),
        "blank_foreign_keys": int(blank.sum()),
        "unknown_keys": sorted(set(foreign[unmatched])),
        "key_matching": "string; exact match after trimming external whitespace",
        "join_cardinality": "many-to-one (responses -> lookup table)",
    }


def perform_join(
    features, responses, *, email_key="id", response_key="email_id", prefix="stimulus_"
):
    """Many-to-one join of `features` onto `responses` (one output row per response).

    `prefix` is prepended to every looked-up column (the lookup key is not repeated);
    an empty prefix keeps the original names, and any name collision raises ValueError.
    """
    report = verify_keys(features, responses, email_key=email_key, response_key=response_key)
    if report["unmatched_response_rows"] or report["blank_foreign_keys"]:
        raise ValueError(
            f"Cannot join on {response_key}: missing/unmatched foreign keys; inspect validation report"
        )
    looked_up = (
        features.drop(columns=email_key)
        .add_prefix(prefix)
        .set_axis(features[email_key].str.strip())
    )
    keyed = responses.set_axis(responses[response_key].str.strip())
    return keyed.join(looked_up, validate="many_to_one").set_axis(responses.index)


def duplicate_pairs(pivot):
    """User/email pairs that occur in more than one pivot row, sorted numerically."""
    pairs = pd.DataFrame(
        {USER_KEY: pivot[USER_KEY].str.strip(), EMAIL_KEY: pivot[EMAIL_KEY].str.strip()}
    )
    repeated = pairs[pairs.duplicated(keep=False)]
    entries = [
        {
            "user_id": user,
            "email_id": email,
            "rows": len(group),
            "pivot_ids": pivot.loc[group.index, PIVOT_ID].tolist(),
        }
        for (user, email), group in repeated.groupby([USER_KEY, EMAIL_KEY])
    ]
    return sorted(entries, key=lambda entry: (int(entry["user_id"]), int(entry["email_id"])))


def join_responses(
    pivot,
    users,
    features,
    *,
    pivot_prefix="",
    user_prefix="user_",
    stimulus_prefix="stimulus_",
    exclude_stimulus_columns=(),
):
    """Join three DataFrames of strings; returns (joined table, report).

    The `exclude_stimulus_columns` of the email table are not copied into the joined table.
    """
    for key in (PIVOT_ID, USER_KEY, EMAIL_KEY):
        if key not in pivot.columns:
            raise ValueError(f"Missing pivot column: {key}")
    features = features.drop(columns=list(exclude_stimulus_columns))
    ids = pivot[PIVOT_ID].str.strip()
    if (ids == "").any() or ids.duplicated().any():
        raise ValueError(f"Pivot {PIVOT_ID} values must be unique and nonempty")

    user_checks = verify_keys(users, pivot, email_key=USER_KEY, response_key=USER_KEY)
    pivot_rows = len(pivot)
    known = pivot[USER_KEY].str.strip().isin(users[USER_KEY].str.strip())
    if not known.all():
        unknown = sorted(set(pivot.loc[~known, USER_KEY].str.strip()))
        print(
            f"Warning: dropped {(~known).sum()} responses of users that do not exist: "
            + ", ".join(user_id or "(blank)" for user_id in unknown),
            file=sys.stderr,
        )
    pivot = pivot[known]
    email_checks = verify_keys(features, pivot, email_key=FEATURES_KEY, response_key=EMAIL_KEY)

    # Joins use the raw key names; pivot columns are renamed afterwards.
    joined = perform_join(
        users, pivot, email_key=USER_KEY, response_key=USER_KEY, prefix=user_prefix
    )
    joined = perform_join(
        features, joined, email_key=FEATURES_KEY, response_key=EMAIL_KEY, prefix=stimulus_prefix
    )
    if pivot_prefix:
        joined = joined.rename(columns={column: pivot_prefix + column for column in pivot.columns})
    if joined.columns.duplicated().any():
        raise ValueError(
            "Column name collision in the joined table; adjust the prefixes in params.yaml"
        )

    users_without_responses = set(users[USER_KEY].str.strip()) - set(pivot[USER_KEY].str.strip())
    report = {
        "pivot_rows": pivot_rows,
        "users_rows": len(users),
        "email_rows": len(features),
        "joined_rows": len(joined),
        "joined_columns": len(joined.columns),
        "users_without_responses": sorted(users_without_responses, key=int),
        "duplicate_user_email_pairs": duplicate_pairs(pivot),
        "prefixes": {"pivot": pivot_prefix, "users": user_prefix, "emails": stimulus_prefix},
        "key_checks": {"users": user_checks, "emails": email_checks},
        "join_cardinality": "many-to-one (pivot -> users) and many-to-one (pivot -> email features)",
    }
    return joined, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pivot_csv", help="Cleaned response pivot table written by clean_pivot (one row per pair)"
    )
    parser.add_argument("users_csv", help="Participant table with the computed measures written by participant_metrics")
    parser.add_argument("features_csv", help="Email feature CSV written by assemble_emails")
    parser.add_argument("output_csv", help="Joined UTF-8 CSV, one row per pivot row")
    parser.add_argument(
        "--report", required=True, help="JSON report with key checks and join counts"
    )
    parser.add_argument(
        "--pivot-prefix", default="", help="Prefix for the pivot columns; empty = none"
    )
    parser.add_argument(
        "--user-prefix", default="user_", help="Prefix for the users columns; empty = none"
    )
    parser.add_argument(
        "--stimulus-prefix",
        default="stimulus_",
        help="Prefix for the email feature columns; empty = none",
    )
    parser.add_argument(
        "--stimulus_columns",
        nargs="*",
        default=[],
        help="Email columns to leave out of the joined table (the exclude section of params.yaml)",
    )
    args = parser.parse_args(argv)
    joined, report = join_responses(
        read_table(args.pivot_csv),
        read_table(args.users_csv),
        read_table(args.features_csv),
        pivot_prefix=args.pivot_prefix,
        user_prefix=args.user_prefix,
        stimulus_prefix=args.stimulus_prefix,
        exclude_stimulus_columns=args.stimulus_columns,
    )
    write_table(args.output_csv, joined)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
