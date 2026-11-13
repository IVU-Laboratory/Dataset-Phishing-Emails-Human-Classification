"""Stage `join_responses`: join the response pivot table with the users table and the email features.

The pivot table (one row per response) is the base of the join: every pivot row is kept, and the
matching user row and email-feature row are attached to it. Any unmatched or blank key stops the stage.
"""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from email_features.core import CSV_DELIMITER
from email_features.tools.validate_participant_join import perform_join, read_table, verify_keys

PIVOT_ID = "ID"
USER_KEY = "user_id"
EMAIL_KEY = "email_id"
FEATURES_KEY = "id"


def join_responses(
    pivot, users, features, *, pivot_prefix="", user_prefix="user_", stimulus_prefix="stimulus_"
):
    """Join three (fields, rows) tables; returns (fields, rows, report)."""
    pivot_fields, pivot_rows = pivot
    user_fields, user_rows = users
    feature_fields, feature_rows = features
    for key in (PIVOT_ID, USER_KEY, EMAIL_KEY):
        if key not in pivot_fields:
            raise ValueError(f"Missing pivot column: {key}")
    ids = [r[PIVOT_ID].strip() for r in pivot_rows]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError(f"Pivot {PIVOT_ID} values must be unique and nonempty")

    user_qa = verify_keys(user_rows, pivot_rows, email_key=USER_KEY, response_key=USER_KEY)
    email_qa = verify_keys(
        feature_rows, pivot_rows, email_key=FEATURES_KEY, response_key=EMAIL_KEY
    )

    # Joins use the raw key names; pivot columns are renamed afterwards.
    fields, rows = perform_join(
        user_fields,
        user_rows,
        pivot_fields,
        pivot_rows,
        email_key=USER_KEY,
        response_key=USER_KEY,
        prefix=user_prefix,
    )
    fields, rows = perform_join(
        feature_fields,
        feature_rows,
        fields,
        rows,
        email_key=FEATURES_KEY,
        response_key=EMAIL_KEY,
        prefix=stimulus_prefix,
    )
    if pivot_prefix:
        rename = {f: pivot_prefix + f for f in pivot_fields}
        fields = [rename.get(f, f) for f in fields]
        rows = [{rename.get(k, k): v for k, v in r.items()} for r in rows]
    if len(set(fields)) != len(fields):
        raise ValueError(
            "Column name collision in the joined table; adjust the prefixes in params.yaml"
        )

    pairs = Counter((r[USER_KEY].strip(), r[EMAIL_KEY].strip()) for r in pivot_rows)
    used_users = {r[USER_KEY].strip() for r in pivot_rows}
    report = {
        "pivot_rows": len(pivot_rows),
        "users_rows": len(user_rows),
        "email_rows": len(feature_rows),
        "joined_rows": len(rows),
        "joined_columns": len(fields),
        "users_without_responses": sorted(
            {r[USER_KEY].strip() for r in user_rows} - used_users, key=int
        ),
        "duplicate_user_email_pairs": [
            {
                "user_id": u,
                "email_id": e,
                "rows": n,
                "pivot_ids": [
                    r[PIVOT_ID]
                    for r in pivot_rows
                    if (r[USER_KEY].strip(), r[EMAIL_KEY].strip()) == (u, e)
                ],
            }
            for (u, e), n in sorted(pairs.items(), key=lambda kv: (int(kv[0][0]), int(kv[0][1])))
            if n > 1
        ],
        "prefixes": {"pivot": pivot_prefix, "users": user_prefix, "emails": stimulus_prefix},
        "key_checks": {"users": user_qa, "emails": email_qa},
        "join_cardinality": "many-to-one (pivot -> users) and many-to-one (pivot -> email features)",
    }
    return fields, rows, report


def write_csv(fields, rows, path):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fields, delimiter=CSV_DELIMITER, extrasaction="raise"
        )
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pivot_csv", help="Response pivot table (one row per user-email response)")
    p.add_argument("users_csv", help="Users table, unique by user_id")
    p.add_argument(
        "features_csv", help="Processed email feature CSV written by the assemble stage"
    )
    p.add_argument("output_csv", help="Joined UTF-8 CSV, one row per pivot row")
    p.add_argument("--report", required=True, help="JSON report with key checks and join counts")
    p.add_argument("--pivot-prefix", default="", help="Prefix for the pivot columns; empty = none")
    p.add_argument(
        "--user-prefix", default="user_", help="Prefix for the users columns; empty = none"
    )
    p.add_argument(
        "--stimulus-prefix",
        default="stimulus_",
        help="Prefix for the email feature columns; empty = none",
    )
    a = p.parse_args(argv)
    fields, rows, report = join_responses(
        read_table(a.pivot_csv),
        read_table(a.users_csv),
        read_table(a.features_csv),
        pivot_prefix=a.pivot_prefix,
        user_prefix=a.user_prefix,
        stimulus_prefix=a.stimulus_prefix,
    )
    write_csv(fields, rows, a.output_csv)
    report_path = Path(a.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Done: {len(rows)} responses x {len(fields)} columns; CSV: {a.output_csv}")


if __name__ == "__main__":
    main()
