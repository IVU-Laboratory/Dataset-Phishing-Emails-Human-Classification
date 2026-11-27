"""Drop the responses of excluded participants, then keep one row for each repeated pair.

A response whose `user_id` is not in the participant table (the excluded participants) is removed
first, so that the counts of the report describe the retained participants only. Of the rows that share a pair, the one with the lowest numeric `ID` (the earliest record) is kept
and the others are dropped; the order of the remaining rows is unchanged. The stage stops if the
rows of a pair differ in any column other than `ID`, because then there is no obvious row to keep.
The report lists, for each repeated pair, the kept and the removed `ID`s.
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from email_features.files import read_table, write_table

PIVOT_ID = "ID"
USER_KEY = "user_id"
EMAIL_KEY = "email_id"


def clean_pivot(pivot, users):
    """Return (pivot with one row per pair, report); raises if the rows of a pair disagree.

    The responses of participants that are not in `users` are dropped first.
    """
    for column in (PIVOT_ID, USER_KEY, EMAIL_KEY):
        if column not in pivot.columns:
            raise ValueError(f"Missing pivot column: {column}")
    retained = pivot[USER_KEY].str.strip().isin(users[USER_KEY].str.strip())
    excluded_ids = sorted(set(pivot.loc[~retained, USER_KEY].str.strip()), key=int)
    excluded_rows = int((~retained).sum())
    exported_rows = len(pivot)
    pivot = pivot[retained]
    pair = pd.DataFrame(
        {
            USER_KEY: pivot[USER_KEY].str.strip(),
            EMAIL_KEY: pivot[EMAIL_KEY].str.strip(),
            PIVOT_ID: pivot[PIVOT_ID].astype(int),
        }
    )
    repeated = pair[pair.duplicated([USER_KEY, EMAIL_KEY], keep=False)]

    answers = pivot.drop(columns=PIVOT_ID).loc[repeated.index]
    answers[[USER_KEY, EMAIL_KEY]] = repeated[[USER_KEY, EMAIL_KEY]]
    disagreeing = answers.groupby([USER_KEY, EMAIL_KEY]).nunique().gt(1).any(axis=1)
    if disagreeing.any():
        pairs = ", ".join(f"({user}, {email})" for user, email in disagreeing[disagreeing].index)
        raise ValueError(f"Repeated pairs with different content: {pairs}")

    earliest = pair.sort_values(PIVOT_ID).drop_duplicates([USER_KEY, EMAIL_KEY]).index
    cleaned = pivot.loc[pivot.index.isin(earliest)]

    entries = [
        {
            "user_id": user,
            "email_id": email,
            "kept_id": int(group[PIVOT_ID].min()),
            "removed_ids": sorted(group[PIVOT_ID].tolist())[1:],
        }
        for (user, email), group in repeated.groupby([USER_KEY, EMAIL_KEY])
    ]
    report = {
        "input_rows": exported_rows,
        "excluded_participant_ids": excluded_ids,
        "excluded_participant_rows": excluded_rows,
        "output_rows": len(cleaned),
        "removed_repeated_rows": len(pivot) - len(cleaned),
        "repeated_pairs": len(entries),
        "pairs": sorted(entries, key=lambda e: (int(e["user_id"]), int(e["email_id"]))),
    }
    return cleaned, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pivot_csv", help="Response pivot table (one row per response)")
    parser.add_argument("users_csv", help="Participant table written by clean_participants")
    parser.add_argument("output_csv", help="Pivot table with one row per user-email pair")
    parser.add_argument("--report", required=True, help="JSON report of the removed rows")
    args = parser.parse_args(argv)

    cleaned, report = clean_pivot(read_table(args.pivot_csv), read_table(args.users_csv))
    write_table(args.output_csv, cleaned)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
