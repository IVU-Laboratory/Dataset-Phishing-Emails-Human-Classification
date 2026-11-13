"""Audit independent human labels and apply adjudicated labels only when complete.

Does not fabricate reviewer labels or declare an unreviewed dataset to be human-validated.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import warnings

from email_features.core import CSV_DELIMITER
from email_features.semantic_prompts import BINARY, DIMENSIONS, FEATURES
from email_features.tools.validate_participant_join import read_table


def valid_label(name, value):
    if name in DIMENSIONS:
        return value in ("0", "1", "2", "3", "4")
    if name in BINARY:
        return value in ("0", "1")
    if name == "sentiment":
        return value in ("neg", "neu", "pos")
    return False


def load_review(path, email_ids):
    fields, rows = read_table(path)
    needed = {"id", "feature", "reviewer_a", "reviewer_b", "consensus"}
    if not needed.issubset(fields):
        raise ValueError("Review CSV missing required fields: " + repr(needed - set(fields)))
    requested = {(id_, name) for id_ in email_ids for name in FEATURES}
    seen = set()
    indexed = {}
    for r in rows:
        key = (r["id"].strip(), r["feature"].strip())
        if key in seen:
            raise ValueError(f"Duplicate annotation pair: {key}")
        seen.add(key)
        if key not in requested:
            raise ValueError(f"Unknown email ID or semantic category: {key}")
        for col in ("reviewer_a", "reviewer_b", "consensus"):
            label = r[col].strip()
            if label and not valid_label(key[1], label):
                raise ValueError(f"Invalid label {label!r} for {key[1]} in {col}")
        indexed[key] = r
    if set(indexed) != requested:
        raise ValueError(
            f"Human-review grid incomplete: {len(requested - set(indexed))} missing pairs"
        )
    return indexed


def calculate_report(review):
    from sklearn.metrics import cohen_kappa_score

    result = {
        "status": "human_review_pending",
        "semantic_categories": len(FEATURES),
        "category_scores": [],
        "all_labels_complete": False,
        "disagreements_before_adjudication": None,
        "note": "Kappa is computed between independent pre-consensus reviewer labels only, never against consensus or LLM votes.",
    }
    total = 0
    disagreements = 0
    fully_labeled = True
    for name in FEATURES:
        items = [r for (id_, f), r in review.items() if f == name]
        pairs = [
            (r["reviewer_a"].strip(), r["reviewer_b"].strip())
            for r in items
            if r["reviewer_a"].strip() and r["reviewer_b"].strip()
        ]
        fully_labeled &= len(pairs) == len(items) and all(x["consensus"].strip() for x in items)
        delta = sum(a != b for a, b in pairs)
        total += len(pairs)
        disagreements += delta
        score = None
        if pairs:
            a, b = zip(*pairs)
            weights = "quadratic" if name in DIMENSIONS else None
            labels = (
                ["0", "1", "2", "3", "4"]
                if name in DIMENSIONS
                else (["0", "1"] if name in BINARY else ["neg", "neu", "pos"])
            )
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                val = float(cohen_kappa_score(a, b, labels=labels, weights=weights))
            score = round(val, 6) if not math.isnan(val) and abs(val) != float("inf") else None
        result["category_scores"].append(
            {
                "feature": name,
                "n_rated": len(pairs),
                "n_disagreements": delta,
                "observed_agreement": round(1 - delta / len(pairs), 6) if pairs else None,
                "cohens_kappa": score,
                "weighting": "quadratic" if name in DIMENSIONS else "unweighted",
            }
        )
    result["n_independently_double_coded"] = total
    result["disagreements_before_adjudication"] = disagreements
    result["observed_agreement_overall"] = round(1 - disagreements / total, 6) if total else None
    result["all_labels_complete"] = bool(fully_labeled)
    result["status"] = "human_review_complete" if fully_labeled else "human_review_pending"
    result["note_on_pooled_kappa"] = (
        "No pooled kappa across mixed ordinal/binary/nominal categories; interpret category-wise kappa."
    )
    return result


def apply_consensus(feature_fields, feature_rows, indexed):
    idset = {r["id"] for r in feature_rows}
    if len(idset) != len(feature_rows):
        raise ValueError("Feature IDs not unique")
    if set(indexed) != {(rid, n) for rid in idset for n in FEATURES}:
        raise ValueError("Human review does not match feature matrix")
    for r in indexed.values():
        if not all(r[c].strip() for c in ("reviewer_a", "reviewer_b", "consensus")):
            raise ValueError(
                "Cannot claim validation: independent and consensus labels are not all present"
            )
    output = []
    for r in feature_rows:
        row = dict(r)
        for n in FEATURES:
            row["sem_" + n + "_final"] = indexed[(r["id"], n)]["consensus"].strip()
        output.append(row)
    return output


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("feature_csv")
    p.add_argument("ratings_csv")
    p.add_argument("--report", required=True)
    p.add_argument(
        "--validated-output",
        help="Write ONLY when all three human fields are complete for all 828 judgments",
    )
    a = p.parse_args(argv)
    feature_fields, feature_rows = read_table(a.feature_csv)
    if "id" not in feature_fields or not {"sem_" + n + "_final" for n in FEATURES}.issubset(
        feature_fields
    ):
        raise ValueError("Input feature matrix is missing id or semantic columns")
    email_ids = [r["id"] for r in feature_rows]
    if len(set(email_ids)) != len(email_ids):
        raise ValueError("Duplicate email IDs")
    indexed = load_review(a.ratings_csv, email_ids)
    report = calculate_report(indexed)
    path = Path(a.report)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if a.validated_output:
        reviewed = apply_consensus(feature_fields, feature_rows, indexed)
        target = Path(a.validated_output)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=feature_fields, delimiter=CSV_DELIMITER)
            writer.writeheader()
            writer.writerows(reviewed)
    print(
        json.dumps(
            {
                "status": report["status"],
                "independent_pairs": report["n_independently_double_coded"],
                "disagreements": report["disagreements_before_adjudication"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
