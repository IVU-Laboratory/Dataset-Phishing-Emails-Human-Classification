"""Stage `validate`: run the integrity checks on the release files and write the validation statistics."""

import argparse
from collections import Counter
import json
from pathlib import Path

from email_features.feature_spec import COLUMNS, ENTRIES, FAMILIES
from email_features.interim import read_json, sha256_of
from email_features.paths import DATA_PROCESSED, REPORTS, RESOURCES
from email_features.semantic_prompts import FEATURES, READINGS
from email_features.tables import read_table

MISSING_MARKERS = ["", "NULL", "null", "NaN"]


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


def compute_stats(csv_file, manifest):
    """Statistics of the published CSV. `manifest` is the JSON the assemble stage wrote."""
    sources = manifest["sources"]
    agreement = manifest["agreement"] or {}
    table = read_table(csv_file)
    fields = list(table.columns)
    ids = table["id"]
    if fields != COLUMNS:
        raise ValueError("Feature catalog and CSV are not aligned")
    if not ids.is_unique:
        raise ValueError("Missing or duplicate email rows")
    constant = [field for field in fields if table[field].nunique() == 1]
    blank = table.apply(lambda column: column.str.strip().isin(MISSING_MARKERS).sum())
    missing = {field: int(count) for field, count in blank.items()}
    duplicates = identical_column_groups(table)
    pairs = counterpart_pairs(table)
    phishing = table["phishing"]
    class_counts = phishing.value_counts().reindex(phishing.unique())
    method_counts = Counter(entry["acquisition_method"] for entry in ENTRIES)
    judgment_fields = method_counts["human_in_the_loop"]
    return {
        "release_status": "reproducible_baseline_not_full_human_validated_release",
        "judgment_protocol": "model_proposals_two_independent_reviewers_consensus",
        "complete_review_grid_bundled": False,
        "acquisition_method_counts": dict(method_counts),
        "judgment_fields": judgment_fields,
        "recorded_model_proposal_field_count": len(FEATURES),
        "complete_model_proposal_archive_for_all_fields_available": False,
        "planned_full_human_review_slots": judgment_fields * len(table),
        "row_count": len(table),
        "field_count": len(fields),
        "column_groups": {family: len(names) for family, names in FAMILIES.items()},
        "class_counts": {label: int(count) for label, count in class_counts.items()},
        "email_id_unique": bool(ids.is_unique),
        "reciprocal_paired_stimuli": len(pairs),
        "reciprocal_pairs": len(pairs) // 2,
        "csv_schema_matches_catalog": True,
        "constant_fields": constant,
        "identical_value_pattern_groups": duplicates,
        "fields_with_missing_values": {
            field: count for field, count in missing.items() if count > 0
        },
        "recorded_semantic_lenses": READINGS,
        "recorded_semantic_categories": len(FEATURES),
        "recorded_semantic_votes": len(table) * READINGS * len(FEATURES),
        "recorded_semantic_unanimous_categories": agreement.get("unanimous"),
        "recorded_semantic_2_of_3_categories": agreement.get("two_of_three"),
        "recorded_semantic_no_majority_categories": agreement.get("no_majority"),
        "annotator_independence": "Three repeated readings by one assistant; not three independent annotators",
        "independent_human_reviewer_labels_supplied": False,
        "human_kappa": "not computable without paired human ratings",
        "participant_responses_included_in_this_release": False,
        "participant_join_key": "id on email side; expected email_id or configured equivalent on responses side",
        "published_csv_sha256": sha256_of(csv_file),
        "source_html_archive_sha256": sources["html_archive_sha256"],
        "source_csv_sha256": sources["csv_sha256"],
        "evidence_inventory_sha256": sha256_of(RESOURCES / "evidence_inventory.json"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output_json", nargs="?", default=str(REPORTS / "TECHNICAL_VALIDATION.json")
    )
    parser.add_argument("--processed-csv", default=str(DATA_PROCESSED / "EmailFeatures.csv"))
    parser.add_argument(
        "--manifest",
        required=True,
        help="Interim JSON with the source hashes and vote agreement, written by the assemble stage",
    )
    args = parser.parse_args(argv)
    stats = compute_stats(args.processed_csv, read_json(args.manifest))
    Path(args.output_json).write_text(
        json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
