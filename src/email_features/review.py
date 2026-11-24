"""Optional full-grid review utilities for 54 non-deterministic email fields.

This optional review grid is not the released 23-descriptor semantic HITL protocol.
In the release, four design descriptors and 27 directly coded cues were imported
from the source, while only the 23 semantic fields underwent LLM-assisted human
review. This module does not establish that all 54 fields were double-reviewed.
"""

import math
import warnings

from sklearn.metrics import cohen_kappa_score

from email_features.coded import BOOLEAN, CATEGORICAL, CODED_NAMES, COUNT
from email_features.files import read_table
from email_features.semantic import BINARY, DIMENSIONS, FEATURES, LABEL_NAMES

SEMANTIC = LABEL_NAMES
JUDGMENT_FIELDS = CODED_NAMES + SEMANTIC
assert len(JUDGMENT_FIELDS) == 54
REVIEW_FIELDS = (
    "id",
    "feature",
    "existing_value",
    "llm_proposal",
    "reviewer_a",
    "reviewer_b",
    "consensus",
    "evidence_note",
)
REVIEWERS = ("reviewer_a", "reviewer_b", "consensus")
SENTIMENTS = ("neg", "neu", "pos")


def semantic_key(name):
    """'sem_urgency_final' -> 'urgency'"""
    return name.removeprefix("sem_").removesuffix("_final")


def is_ordinal(name):
    """Counts and the 0-4 dimensions are compared with a quadratic-weighted kappa."""
    return name in COUNT or (name in SEMANTIC and semantic_key(name) in DIMENSIONS)


def canonical(name, value):
    """The canonical CSV text of a label, or ValueError. 'NA' marks an unobservable value."""
    text = str(value).strip()
    if text == "NA":
        return text
    if name in CATEGORICAL and text in CATEGORICAL[name]:
        return text
    if name in BOOLEAN and text.casefold() in ("true", "1"):
        return "True"
    if name in BOOLEAN and text.casefold() in ("false", "0"):
        return "False"
    if name in COUNT and text.isdigit():
        return str(int(text))
    if name in SEMANTIC:
        key = semantic_key(name)
        if key in DIMENSIONS and text in ("0", "1", "2", "3", "4"):
            return text
        if key in BINARY and text in ("0", "1"):
            return text
        if key == "sentiment" and text in SENTIMENTS:
            return text
    raise ValueError(f"Invalid value {text!r} for judgment feature {name}")


def valid_label(name, value):
    """Whether `value` is allowed for `name`; a bare semantic key like 'urgency' is accepted."""
    if name in FEATURES:
        name = "sem_" + name + "_final"
    try:
        canonical(name, value)
    except ValueError:
        return False
    return True


def load_review(path, email_ids):
    """The review grid as {(email id, feature): row}; it must hold every expected slot once."""
    table = read_table(path)
    needed = {"id", "feature", *REVIEWERS}
    if not needed.issubset(table.columns):
        raise ValueError("Missing review headers: " + str(needed - set(table.columns)))
    email_ids = list(email_ids)
    if len(set(email_ids)) != len(email_ids):
        raise ValueError("Duplicate email IDs in reference matrix")
    expected = {(email_id, name) for email_id in email_ids for name in JUDGMENT_FIELDS}
    review = {}
    for row in table.to_dict("records"):
        key = (row["id"].strip(), row["feature"].strip())
        if key in review:
            raise ValueError(f"Duplicate human rating slot: {key}")
        if key not in expected:
            raise ValueError(f"Unexpected email ID/feature in review: {key}")
        for column in REVIEWERS:
            label = row[column].strip()
            if label:
                canonical(key[1], label)
            if label == "NA" and not row.get("evidence_note", "").strip():
                raise ValueError(f"NA needs an explicit evidence note: {key}")
        review[key] = row
    if expected - set(review):
        raise ValueError(
            f"Incomplete human review GRID: missing {len(expected - set(review))} expected rows"
        )
    return review


def feature_kappa(name, pairs):
    """Cohen's kappa of the comparable reviewer pairs, None when it is not defined."""
    first, second = zip(*pairs, strict=True)
    if is_ordinal(name):
        numbers = [int(label) for label in first + second]
        labels = [str(number) for number in range(min(numbers), max(numbers) + 1)]
    else:
        labels = sorted(set(first + second))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        value = float(
            cohen_kappa_score(
                first, second, labels=labels, weights="quadratic" if is_ordinal(name) else None
            )
        )
    return round(value, 6) if math.isfinite(value) else None


def calculate_report(review):
    """Agreement of the independent reviewers before the consensus, per feature and overall."""
    scores = []
    complete = True
    double_rated = 0
    disagreements = 0
    excluded = 0
    for name in JUDGMENT_FIELDS:
        slots = [row for (_, feature), row in review.items() if feature == name]
        given = [
            (row["reviewer_a"].strip(), row["reviewer_b"].strip())
            for row in slots
            if row["reviewer_a"].strip() and row["reviewer_b"].strip()
        ]
        complete &= len(given) == len(slots) and all(row["consensus"].strip() for row in slots)
        pairs = [(canonical(name, a), canonical(name, b)) for a, b in given]
        differing = sum(a != b for a, b in pairs)
        comparable = [(a, b) for a, b in pairs if "NA" not in (a, b)]
        double_rated += len(pairs)
        disagreements += differing
        excluded += len(pairs) - len(comparable)
        scores.append(
            {
                "feature": name,
                "n_double_rated": len(pairs),
                "n_comparable": len(comparable),
                "disagreements": differing,
                "observed_agreement": round(1 - differing / len(pairs), 6) if pairs else None,
                "cohens_kappa": feature_kappa(name, comparable) if comparable else None,
                "weighting": "quadratic" if is_ordinal(name) else "unweighted",
            }
        )
    return {
        "status": "human_review_complete" if complete else "human_review_pending",
        "judgment_features": len(JUDGMENT_FIELDS),
        "category_scores": scores,
        "all_labels_complete": complete,
        "method": (
            "Independent human A/B decisions before consensus. "
            "Weighted quadratic kappa for ordinal/count labels."
        ),
        "not_model_votes": (
            "Three same-model readings are proposals, not independent human assessors."
        ),
        "n_independently_double_coded": double_rated,
        "disagreements_before_adjudication": disagreements,
        "pre_adjudication_observed_agreement": (
            round(1 - disagreements / double_rated, 6) if double_rated else None
        ),
        "n_missing_comparisons_excluded_from_kappa": excluded,
        "pooled_kappa": "not computed: different scales and category structures",
    }


def apply_consensus(feature_fields, feature_rows, review):
    """The feature rows with the consensus of each judgment field; 'NA' becomes a blank cell."""
    ids = [row["id"] for row in feature_rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate ids in feature data")
    if not set(JUDGMENT_FIELDS).issubset(feature_fields):
        raise ValueError("Feature matrix must include all 54 non-deterministic columns")
    if set(review) != {(email_id, name) for email_id in ids for name in JUDGMENT_FIELDS}:
        raise ValueError("Human review grid does not match dataset identifiers or feature names")
    for key, row in review.items():
        if not all(row.get(column, "").strip() for column in REVIEWERS):
            raise ValueError(f"Unreviewed field: {key}")
        for column in REVIEWERS:
            canonical(key[1], row[column])
    reviewed = []
    for row in feature_rows:
        record = dict(row)
        for name in JUDGMENT_FIELDS:
            label = canonical(name, review[(row["id"], name)]["consensus"])
            record[name] = "" if label == "NA" else label
        reviewed.append(record)
    return reviewed
