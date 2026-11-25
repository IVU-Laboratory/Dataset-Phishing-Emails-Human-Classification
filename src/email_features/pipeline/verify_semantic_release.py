"""Check that the released tables agree on the 23 semantic descriptors.

The email table, the participant table and the joined responses table must have the sizes that
the join reported, unique identifiers, all 23 semantic columns, and every response must carry the
same semantic values as its email. The stage fails, after writing its report, if any check does.
"""

import argparse
import json
from pathlib import Path
import sys

from email_features.catalog import COLUMNS as EMAIL_COLUMNS
from email_features.files import read_json, read_table
from email_features.semantic import LABEL_NAMES

MAX_MISMATCHES = 50
SHOWN_MISMATCHES = 5


def size_problems(emails, users, responses, join):
    """Descriptions of the tables whose rows or columns differ from what the join reported."""
    expected = {
        "emails": (len(EMAIL_COLUMNS), join["email_rows"]),
        "users": (None, join["users_rows"]),
        "responses": (join["joined_columns"], join["joined_rows"]),
    }
    tables = {"emails": emails, "users": users, "responses": responses}
    problems = []
    for name, (columns, rows) in expected.items():
        table = tables[name]
        if (columns is not None and len(table.columns) != columns) or len(table) != rows:
            problems.append(
                f"{name}: expected {rows} rows x {columns if columns is not None else 'any'} "
                f"fields, got {len(table)} x {len(table.columns)}"
            )
    return problems


def response_mismatches(emails, responses, prefix):
    """(row number in the CSV, column, "got != want") of responses that differ from their email."""
    by_id = emails.set_index("id")
    mismatches = []
    for name in LABEL_NAMES:
        wanted = responses["email_id"].map(by_id[name])
        for position in responses.index[responses[prefix + name] != wanted]:
            mismatches.append(
                (
                    position + 2,
                    name,
                    f"{responses.at[position, prefix + name]} != {wanted[position]}",
                )
            )
            if len(mismatches) >= MAX_MISMATCHES:
                return mismatches
    return mismatches


def verify(emails, users, responses, join):
    """The report of all checks as a dictionary; "errors" is empty when everything passes."""
    prefixes = join["prefixes"]
    problems = size_problems(emails, users, responses, join)
    if not emails["id"].is_unique:
        problems.append("Email identifiers must be unique")
    if not users["user_id"].is_unique:
        problems.append("Participant identifiers must be unique")
    if not set(LABEL_NAMES) <= set(emails.columns):
        problems.append("Email semantic features missing")
    if not {prefixes["emails"] + name for name in LABEL_NAMES} <= set(responses.columns):
        problems.append("Prefixed response semantic features missing")
    if not problems:
        mismatches = response_mismatches(emails, responses, prefixes["emails"])
        if mismatches:
            problems.append(
                "Response/email feature mismatch: " + str(mismatches[:SHOWN_MISMATCHES])
            )
    constant = [name for name in LABEL_NAMES if emails[name].nunique() == 1]
    return {
        "status": "PASS" if not problems else "FAIL",
        "email_rows": len(emails),
        "user_rows": len(users),
        "response_rows": len(responses),
        "semantic_fields_checked": len(LABEL_NAMES),
        "constant_semantic_fields": constant if not problems else [],
        "social_proof_positive_emails": int((emails["sem_pp_social_proof_final"] == "1").sum()),
        "errors": problems,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emails", required=True, help="Released emails.csv")
    parser.add_argument("--users", required=True, help="Released users.csv")
    parser.add_argument(
        "--responses", required=True, help="Released users_responses_to_emails.csv"
    )
    parser.add_argument(
        "--join-report", required=True, help="JSON written by join_responses (sizes and prefixes)"
    )
    parser.add_argument("--report", required=True, help="JSON with the result of the checks")
    args = parser.parse_args(argv)
    summary = verify(
        read_table(args.emails),
        read_table(args.users),
        read_table(args.responses),
        read_json(args.join_report),
    )
    Path(args.report).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if summary["errors"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
