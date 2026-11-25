"""Apply the human review of the 23 semantic descriptors to the email table.

This is the human-in-the-loop stop of the pipeline. The stage runs only once the ratings file
exists and is a complete review of the form written by `semantic_review_template`; otherwise it
stops with a HUMAN REVIEW REQUIRED message and writes nothing.

The ratings file holds, for every email and descriptor, the model proposal, the independent
ratings of reviewers A and B and their consensus. The stage replaces each proposal in the email
table by the consensus, computes the agreement of the two reviewers before the consensus, and
lists every cell that the consensus changed. That the reviewers worked independently is a fact
of the study design that the file cannot prove.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import pandas as pd
from sklearn.metrics import cohen_kappa_score

from email_features.catalog import COLUMNS as EMAIL_COLUMNS
from email_features.files import ENCODING, read_table, sha256_of, write_table
from email_features.pipeline.semantic_review_template import COLUMNS, HUMAN_COLUMNS
from email_features.semantic import BINARY, DIMENSIONS, LABEL_NAMES, LABELS

ORDINAL = tuple("sem_" + name + "_final" for name in DIMENSIONS)
BINARY_LABELS = tuple("sem_" + name + "_final" for name in BINARY)
SENTIMENT = "sem_sentiment_final"
SLOT = ["email_id", "feature"]
PROPOSALS = ["existing_value", "llm_proposal"]
ORDINAL_VALUES = ("0", "1", "2", "3", "4")

DOMAINS = {name: set(ORDINAL_VALUES) for name in ORDINAL}
DOMAINS.update({name: {"0", "1"} for name in BINARY_LABELS})
DOMAINS[SENTIMENT] = set(LABELS)


def stop(message):
    """End the stage with an explanation; the pipeline waits here for the human review."""
    sys.exit("HUMAN REVIEW REQUIRED: " + message)


def check_review_is_ready(template_path, ratings_path):
    """Stop, with what to do next, unless the ratings are a complete review of this template."""
    if not Path(ratings_path).exists():
        stop(
            f"fill reviewer_a, reviewer_b and consensus in a copy of {template_path}, save it as "
            f"{ratings_path}, track it with `dvc add {ratings_path}`, then run dvc repro again."
        )
    template = read_table(template_path)
    ratings = read_table(ratings_path)
    missing = set(COLUMNS) - set(ratings.columns)
    if missing:
        raise ValueError(f"Missing required reviewer-record columns: {sorted(missing)}")

    wanted = template.set_index(SLOT)[PROPOSALS]
    given = ratings.set_index(SLOT)[PROPOSALS]
    if given.index.has_duplicates or set(given.index) != set(wanted.index):
        stop(
            f"{ratings_path} does not have the slots of {template_path}; start again from the "
            "current template."
        )
    stale = int((given.reindex(wanted.index) != wanted).any(axis=1).sum())
    if stale:
        stop(
            f"the proposals changed: {stale} of {len(wanted)} slots in {ratings_path} differ "
            f"from {template_path}. Review again, starting from the current template."
        )
    blank = ratings[list(HUMAN_COLUMNS)].apply(lambda column: column.str.strip() == "")
    pending = int(blank.any(axis=1).sum())
    if pending:
        stop(
            f"{pending} of {len(ratings)} slots in {ratings_path} still lack reviewer_a, "
            "reviewer_b or consensus."
        )
    return ratings


def validate_ratings(ratings, emails):
    """Check every rating against its value domain and the email table; ValueError otherwise."""
    source = emails.set_index("id")
    expected = {(email_id, name) for email_id in emails["id"] for name in LABEL_NAMES}
    seen = set()
    for row in ratings.itertuples(index=False):
        key = (row.email_id, row.feature)
        if key in seen:
            raise ValueError(f"Duplicate review record: {key}")
        if key[0] not in source.index or key[1] not in DOMAINS:
            raise ValueError(f"Unrecognized email/feature key: {key}")
        for column in PROPOSALS + list(HUMAN_COLUMNS):
            # NA marks a value that a reviewer judged unobservable; it is never a valid consensus
            allowed = DOMAINS[key[1]] | (
                {"NA"} if column in ("reviewer_a", "reviewer_b") else set()
            )
            if getattr(row, column) not in allowed:
                raise ValueError(
                    f"Out-of-domain or missing {column} for {key}: {getattr(row, column)!r}"
                )
        if row.llm_proposal != row.existing_value:
            raise ValueError(
                f"LLM proposal and original label disagree for {key}; verify source provenance"
            )
        if row.existing_value != source.at[key[0], key[1]]:
            raise ValueError(
                f"Original {key} differs from the assembled email table. Ratings file: "
                f"{row.existing_value!r}, email table: {source.at[key[0], key[1]]!r}; check the "
                "dataset version and the original votes before updating."
            )
        if row.consensus not in (row.reviewer_a, row.reviewer_b):
            raise ValueError(
                f"Consensus differs from both ratings for {key}; requires separate documented "
                "adjudication"
            )
        seen.add(key)
    if seen != expected:
        raise ValueError(
            f"Reviewer grid does not cover exactly {len(emails)} emails x {len(LABEL_NAMES)} features"
        )


def feature_agreement(name, pairs, n_emails):
    """Agreement of the two reviewers on one descriptor; NA pairs are excluded and counted."""
    comparable = [(a, b) for a, b in pairs if "NA" not in (a, b)]
    first = [a for a, _ in comparable]
    second = [b for _, b in comparable]
    agreed = sum(a == b for a, b in comparable)
    kappa = float("nan")
    if comparable and name in ORDINAL:
        kappa = cohen_kappa_score(
            list(map(int, first)),
            list(map(int, second)),
            labels=list(range(len(ORDINAL_VALUES))),
            weights="quadratic",
        )
    elif comparable:
        kappa = cohen_kappa_score(first, second, labels=sorted(DOMAINS[name]))
    row = {
        "feature": name,
        "weighting": "quadratic" if name in ORDINAL else "unweighted",
        "n_double_rated": n_emails,
        "n_comparable": len(comparable),
        "n_excluded_na": n_emails - len(comparable),
        "exact_agreement": round(agreed / len(comparable), 8) if comparable else "",
        "disagreements": len(comparable) - agreed,
        "cohens_kappa": round(float(kappa), 8) if math.isfinite(kappa) else "",
        "status": "ESTIMABLE" if math.isfinite(kappa) else "UNDEFINED",
    }
    return row, len(comparable), agreed


def agreement(ratings, n_emails):
    """(per-descriptor table, comparable pairs, agreeing pairs) of the reviewers' ratings."""
    rows = []
    comparisons = 0
    agreements = 0
    for name, group in ratings.groupby("feature", sort=False):
        pairs = list(zip(group["reviewer_a"], group["reviewer_b"], strict=True))
        row, comparable, agreed = feature_agreement(name, pairs, n_emails)
        rows.append(row)
        comparisons += comparable
        agreements += agreed
    # Descriptors are reported in the order of the email table
    rows.sort(key=lambda row: LABEL_NAMES.index(row["feature"]))
    return pd.DataFrame(rows, dtype=object), comparisons, agreements


def apply_consensus(emails, ratings):
    """(email table with the consensus in the 23 columns, list of the changed cells)."""
    consensus = ratings.set_index(SLOT)["consensus"]
    revised = emails.copy()
    changes = []
    for index, email_id in emails["id"].items():
        for name in LABEL_NAMES:
            new = consensus[(email_id, name)]
            old = emails.at[index, name]
            if old != new:
                changes.append(
                    {
                        "email_id": email_id,
                        "feature": name,
                        "original_value": old,
                        "adjudicated_value": new,
                    }
                )
            revised.at[index, name] = new
    return revised, changes


def write_plain_bom_table(path, table):
    """Write a DataFrame as CSV with a byte-order mark and LF line endings."""
    table.to_csv(path, index=False, encoding=ENCODING, lineterminator="\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-emails", required=True, help="Email table with the proposals")
    parser.add_argument(
        "--template", required=True, help="Blank form written by semantic_review_template"
    )
    parser.add_argument("--ratings", required=True, help="Human ratings, filled from the form")
    parser.add_argument("--output-emails", required=True, help="Email table with the consensus")
    parser.add_argument("--agreement", required=True, help="JSON with the agreement summary")
    parser.add_argument("--per-feature", required=True, help="CSV of the agreement per descriptor")
    parser.add_argument("--changes", required=True, help="CSV of the cells the consensus changed")
    args = parser.parse_args(argv)

    outputs = [args.output_emails, args.agreement, args.per_feature, args.changes]
    if len(set(outputs)) != len(outputs):
        raise ValueError("Each output path must be unique")
    inputs = {Path(args.source_emails).resolve(), Path(args.ratings).resolve()}
    for output in map(Path, outputs):
        if output.resolve() in inputs:
            raise ValueError("Will not overwrite an input file")
        output.parent.mkdir(parents=True, exist_ok=True)

    ratings = check_review_is_ready(args.template, args.ratings)
    emails = read_table(args.source_emails)
    if list(emails.columns) != EMAIL_COLUMNS:
        raise ValueError("The email table does not match the feature catalog")
    validate_ratings(ratings, emails)

    per_feature, comparisons, agreements = agreement(ratings, len(emails))
    estimable = pd.Series([v for v in per_feature["cohens_kappa"] if v != ""], dtype=float)
    revised, changes = apply_consensus(emails, ratings)
    summary = {
        "scope": f"{len(LABEL_NAMES)} independently supplied semantic descriptor ratings",
        "n_emails": len(emails),
        "n_descriptors": len(LABEL_NAMES),
        "n_double_rated_pairs": len(ratings),
        "n_agreements": agreements,
        "n_disagreements": comparisons - agreements,
        "exact_agreement": agreements / comparisons,
        "n_estimable_coefficients": len(estimable),
        "median_per_feature_cohens_kappa": float(estimable.median()) if len(estimable) else None,
        "q1": float(estimable.quantile(0.25)) if len(estimable) else None,
        "q3": float(estimable.quantile(0.75)) if len(estimable) else None,
        "weights": (
            f"quadratic for {len(ORDINAL)} ordinal fields; unweighted for "
            f"{len(BINARY_LABELS)} binary and one nominal field"
        ),
        "individual_adjudication_rationale_records_complete": False,
        "historical_independence_requires_external_research_evidence": True,
        "sha256_source_emails": sha256_of(args.source_emails),
        "sha256_review_records": sha256_of(args.ratings),
        "n_changed_semantic_cells": len(changes),
    }

    write_table(args.output_emails, revised)
    columns = ["email_id", "feature", "original_value", "adjudicated_value"]
    write_plain_bom_table(args.changes, pd.DataFrame(changes, columns=columns, dtype=object))
    write_plain_bom_table(args.per_feature, per_feature)
    Path(args.agreement).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "changed_cells": len(changes),
                "agreement": round(summary["exact_agreement"], 6),
                "median_kappa": round(summary["median_per_feature_cohens_kappa"], 6),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
