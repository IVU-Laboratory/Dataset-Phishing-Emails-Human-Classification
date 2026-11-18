"""Stage `dist`: collect the released datasets into one folder under their public file names.

The files are copied byte for byte, so each released file has the same hash as its source.
"""

import argparse
from pathlib import Path
import shutil


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist_dir", help="Output folder, created if missing")
    parser.add_argument("--emails", required=True, help="Email features CSV -> emails.csv")
    parser.add_argument("--users", required=True, help="Users CSV -> users.csv")
    parser.add_argument(
        "--responses",
        required=True,
        help="User-email responses CSV -> users_responses_to_emails.csv",
    )
    args = parser.parse_args(argv)
    dist_dir = Path(args.dist_dir)
    dist_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.emails, dist_dir / "emails.csv")
    shutil.copyfile(args.users, dist_dir / "users.csv")
    shutil.copyfile(args.responses, dist_dir / "users_responses_to_emails.csv")


if __name__ == "__main__":
    main()
