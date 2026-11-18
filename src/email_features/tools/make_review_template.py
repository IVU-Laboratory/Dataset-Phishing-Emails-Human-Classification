"""Create a blank human-rating form (54 judgments per email) with traceable model proposals.

No reviewer or consensus values are filled in. Model vote records are checked against the
source hash of each email, so labels cannot be attached to a different message.

    python -m email_features.tools.make_review_template data/processed/EmailFeatures.csv \\
        references/human_annotation_ratings_template.csv
"""

import argparse
from pathlib import Path

import pandas as pd

from email_features.annotation import aggregate_semantic_labels
from email_features.coded_annotation import aggregate
from email_features.coded_votes_recorded import recorded_votes as recorded_coded_votes
from email_features.interim import read_json
from email_features.paths import DATA_EXTERNAL, PROJECT_ROOT
from email_features.tables import read_table, write_table
from email_features.tools.human_annotation_review import (
    JUDGMENT_FIELDS,
    REVIEW_FIELDS,
)
from email_features.votes_recorded import recorded_votes as recorded_semantic_votes


def proposals(rows, coded_votes_file, semantic_votes_file):
    """{email id: {feature: majority of the model readings}}; empty when no file is given."""
    by_email = {row["id"]: {} for row in rows}
    if coded_votes_file:
        labels = aggregate(rows, recorded_coded_votes(rows, coded_votes_file))
        for row, values in zip(rows, labels, strict=True):
            by_email[row["id"]].update(values)
    if semantic_votes_file:
        judgments = recorded_semantic_votes(rows, semantic_votes_file)
        for row, values in zip(rows, aggregate_semantic_labels(rows, judgments), strict=True):
            by_email[row["id"]].update(values)
    return by_email


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature_csv")
    parser.add_argument("output_csv")
    parser.add_argument(
        "--emails",
        default=str(PROJECT_ROOT / "data" / "interim" / "emails.json"),
        help="Interim JSON written by the prepare stage",
    )
    parser.add_argument("--coded-votes-file", help="Recorded coded votes (coded_votes_v1)")
    parser.add_argument(
        "--semantic-votes-file",
        default=str(DATA_EXTERNAL / "semantic_votes.json"),
        help="Recorded semantic votes; pass an empty string to leave those proposals blank",
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if Path(args.output_csv).exists() and not args.overwrite:
        parser.error("Output exists; use --overwrite to replace it")

    features = read_table(args.feature_csv)
    if "id" not in features.columns or not set(JUDGMENT_FIELDS).issubset(features.columns):
        raise ValueError("Feature CSV does not contain all 54 judgment fields")
    if not features["id"].is_unique:
        raise ValueError("Feature IDs are not unique")
    rows = read_json(args.emails)["rows"]
    if {row["id"] for row in rows} != set(features["id"]):
        raise ValueError("Source ID set mismatch")
    proposed = proposals(rows, args.coded_votes_file, args.semantic_votes_file)

    slots = []
    for email_id in features["id"]:
        for name in JUDGMENT_FIELDS:
            value = proposed[email_id].get(name)
            slots.append(
                {
                    "id": email_id,
                    "feature": name,
                    # The baseline value is withheld so that it cannot anchor the reviewers
                    "existing_value": "",
                    "llm_proposal": "" if value is None else str(value),
                    "reviewer_a": "",
                    "reviewer_b": "",
                    "consensus": "",
                    "evidence_note": "",
                }
            )
    write_table(args.output_csv, pd.DataFrame(slots, columns=REVIEW_FIELDS, dtype=str))
    print(
        f"Created {len(slots)} unreviewed slots: {len(features)} emails x {len(JUDGMENT_FIELDS)}"
    )


if __name__ == "__main__":
    main()
