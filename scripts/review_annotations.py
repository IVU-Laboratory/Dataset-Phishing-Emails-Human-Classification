"""Audit a completed human review of the judgment fields (not a DVC stage).

Computes the reviewer agreement before the consensus and, with --validated-output, writes the
feature table with the consensus labels. Requires complete independent and adjudicated ratings.
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from email_features.files import read_table, write_table
from email_features.review import apply_consensus, calculate_report, load_review


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature_csv")
    parser.add_argument("ratings_csv")
    parser.add_argument("--report", required=True)
    parser.add_argument(
        "--validated-output",
        help="Requires complete independent and adjudicated ratings for all 54 fields x emails",
    )
    args = parser.parse_args(argv)
    features = read_table(args.feature_csv)
    if "id" not in features.columns:
        raise ValueError("Missing email id")
    review = load_review(args.ratings_csv, features["id"])
    report = calculate_report(review)
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.validated_output:
        if Path(args.validated_output).exists():
            raise FileExistsError(args.validated_output)
        reviewed = apply_consensus(list(features.columns), features.to_dict("records"), review)
        write_table(
            args.validated_output, pd.DataFrame(reviewed, columns=features.columns, dtype=str)
        )
    print(
        json.dumps(
            {
                "status": report["status"],
                "n_double_rated": report["n_independently_double_coded"],
                "disagreements": report["disagreements_before_adjudication"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
