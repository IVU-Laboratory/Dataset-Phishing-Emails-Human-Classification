"""Build a verified HITL export only from both model archives and a completed A/B review.

This command checks file evidence, not the social fact of reviewer independence.
The ratings must have been produced and completed from the template of `make_review_template`.
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from email_features.annotation import aggregate_semantic_labels
from email_features.coded_annotation import aggregate
from email_features.coded_votes_recorded import recorded_votes as recorded_coded_votes
from email_features.interim import read_json, sha256_of
from email_features.paths import DATA_PROCESSED, PROJECT_ROOT
from email_features.tables import read_table, write_table
from email_features.tools.human_annotation_review import (
    JUDGMENT_FIELDS,
    apply_consensus,
    calculate_report,
    canonical,
    load_review,
)
from email_features.votes_recorded import recorded_votes as recorded_semantic_votes


def verify_proposals(rows, review, coded_votes_file, semantic_votes_file):
    """Every proposal in the review grid must equal the majority of the recorded readings."""
    coded = aggregate(rows, recorded_coded_votes(rows, coded_votes_file))
    semantic = aggregate_semantic_labels(rows, recorded_semantic_votes(rows, semantic_votes_file))
    for row, coded_values, semantic_values in zip(rows, coded, semantic, strict=True):
        for name, value in {**coded_values, **semantic_values}.items():
            proposal = review[(row["id"], name)].get("llm_proposal", "").strip()
            expected = "" if value is None else canonical(name, value)
            found = canonical(name, proposal) if proposal else ""
            if found != expected:
                raise ValueError(
                    f"Model proposal mismatch for {row['id']}/{name}: "
                    f"review={found!r}, recorded={expected!r}"
                )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coded-votes-file", required=True)
    parser.add_argument("--semantic-votes-file", required=True)
    parser.add_argument("--human-ratings", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument(
        "--emails",
        default=str(PROJECT_ROOT / "data" / "interim" / "emails.json"),
        help="Interim JSON written by the prepare stage",
    )
    parser.add_argument("--feature-csv", default=str(DATA_PROCESSED / "EmailFeatures.csv"))
    args = parser.parse_args(argv)
    output = Path(args.output_dir)
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be new or empty to protect immutable releases")

    rows = read_json(args.emails)["rows"]
    features = read_table(args.feature_csv)
    if list(features["id"]) != [row["id"] for row in rows]:
        raise ValueError("The feature CSV does not list the prepared emails")
    review = load_review(args.human_ratings, features["id"])
    report = calculate_report(review)
    if report["status"] != "human_review_complete":
        raise ValueError("The complete independent-human review is required")
    verify_proposals(rows, review, args.coded_votes_file, args.semantic_votes_file)

    output.mkdir(parents=True, exist_ok=True)
    validated_csv = output / "EmailFeatures_HITL.csv"
    agreement_json = output / "human_agreement.json"
    reviewed = apply_consensus(list(features.columns), features.to_dict("records"), review)
    write_table(validated_csv, pd.DataFrame(reviewed, columns=features.columns, dtype=str))
    agreement_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    artifact = {
        "release_status": "HITL_consensus_exported_from_supplied_evidence",
        "email_count": len(rows),
        "feature_count": len(features.columns),
        "judgment_feature_count": len(JUDGMENT_FIELDS),
        "independent_review_slots": len(rows) * len(JUDGMENT_FIELDS),
        "recorded_model_vote_evidence": (
            "both schema-specific archives checked against email source hashes"
        ),
        "social_independence_of_reviewers": "requires research-team verification",
        "sha256": {
            "model_cue_votes": sha256_of(args.coded_votes_file),
            "model_context_votes": sha256_of(args.semantic_votes_file),
            "reviewer_adjudication": sha256_of(args.human_ratings),
            "feature_csv": sha256_of(args.feature_csv),
            "validated_csv": sha256_of(validated_csv),
            "human_agreement": sha256_of(agreement_json),
        },
    }
    (output / "VALIDATED_ARTIFACT.json").write_text(
        json.dumps(artifact, indent=2) + "\n", encoding="utf-8"
    )
    print("Export complete:", output)


if __name__ == "__main__":
    main()
