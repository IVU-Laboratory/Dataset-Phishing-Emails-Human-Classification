"""Drop the excluded participants from the participant table.

The participants listed in --exclude_user_ids are removed. An ID that is not in the table only
prints a warning. Everything else passes through unchanged.
"""

import argparse
import sys

from email_features.files import read_table, write_plain_table
from email_features.participants import USER_KEY


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users_csv", help="Participant table")
    parser.add_argument("output_csv", help="Participant table without the excluded participants")
    parser.add_argument(
        "--exclude_user_ids", nargs="*", default=[], help="user_id of each excluded participant"
    )
    args = parser.parse_args(argv)

    users = read_table(args.users_csv)
    excluded = [str(user_id) for user_id in args.exclude_user_ids]
    for user_id in excluded:
        if user_id not in set(users[USER_KEY]):
            print(
                f"Warning: excluded participant {user_id} is not in {args.users_csv}",
                file=sys.stderr,
            )
    write_plain_table(args.output_csv, users[~users[USER_KEY].isin(excluded)])


if __name__ == "__main__":
    main()
