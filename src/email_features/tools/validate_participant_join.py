"""Validate email-ID foreign keys; optionally join separately held participant records.

Responses remain in their own file. This utility does not send data to a service.
Run only after ethics, consent, privacy and sharing permissions are verified.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from email_features.core import CSV_DELIMITER


def read_table(path):
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=CSV_DELIMITER)
        fields = reader.fieldnames or []
        if not fields or len(fields) != len(set(fields)):
            raise ValueError(f"Invalid/duplicate headers in {path}")
        rows = list(reader)
        if any(None in item or any(v is None for v in item.values()) for item in rows):
            raise ValueError(f"Malformed row in {path}")
    return fields, rows


def verify_keys(feature_rows, response_rows, *, email_key="id", response_key="email_id"):
    if not feature_rows:
        raise ValueError("Feature dataset is empty")
    if email_key not in feature_rows[0]:
        raise ValueError("Missing email key: " + email_key)
    if response_rows and response_key not in response_rows[0]:
        raise ValueError("Missing response key: " + response_key)
    ids = [x[email_key].strip() for x in feature_rows]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError(f"Lookup keys ({email_key}) must be unique and nonempty")
    foreign = [x[response_key].strip() for x in response_rows]
    empty = sum(not v for v in foreign)
    unknown = sorted({v for v in foreign if v and v not in set(ids)})
    total = len(foreign)
    result = {
        "email_stimuli": len(ids),
        "participant_records": total,
        "matched_response_records": sum(v in set(ids) for v in foreign),
        "unmatched_response_records": sum(bool(v) and v not in set(ids) for v in foreign),
        "blank_email_foreign_keys": empty,
        "unknown_email_ids": unknown,
        "email_id_dtype": "string; exact match after trimming external whitespace",
        "join_cardinality": "many-to-one (responses -> email features)",
    }
    return result


def perform_join(
    feature_fields,
    feature_rows,
    response_fields,
    response_rows,
    *,
    email_key="id",
    response_key="email_id",
    prefix="stimulus_",
):
    """Many-to-one join of `feature_rows` onto `response_rows`.

    `prefix` is prepended to every looked-up column (the lookup key is not repeated);
    an empty prefix keeps the original names, and any name collision raises ValueError.
    """
    report = verify_keys(
        feature_rows, response_rows, email_key=email_key, response_key=response_key
    )
    if report["unmatched_response_records"] or report["blank_email_foreign_keys"]:
        raise ValueError(
            f"Cannot join on {response_key}: missing/unmatched foreign keys; inspect validation report"
        )
    lookup = {x[email_key].strip(): x for x in feature_rows}
    new_fields = [prefix + k for k in feature_fields if k != email_key]
    if len(set(new_fields)) != len(new_fields) or set(new_fields) & set(response_fields):
        raise ValueError(f"Column name collision when joining with prefix {prefix!r}")
    fields = list(response_fields) + new_fields
    rows = []
    for r in response_rows:
        joined = dict(r)
        feat = lookup[r[response_key].strip()]
        joined.update({prefix + k: feat[k] for k in feature_fields if k != email_key})
        rows.append(joined)
    return fields, rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("email_features_csv")
    p.add_argument("participant_responses_csv")
    p.add_argument("--email-key", default="id")
    p.add_argument("--response-key", default="email_id")
    p.add_argument("--report", required=True, help="JSON validation report")
    p.add_argument(
        "--join-output", help="Optional joined CSV; do not publish without privacy review"
    )
    a = p.parse_args(argv)
    ff, fr = read_table(a.email_features_csv)
    rf, rr = read_table(a.participant_responses_csv)
    if a.response_key not in rf:
        p.error(f"No response key {a.response_key!r} in responses")
    report = verify_keys(fr, rr, email_key=a.email_key, response_key=a.response_key)
    out = Path(a.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if a.join_output:
        fields, joined = perform_join(
            ff, fr, rf, rr, email_key=a.email_key, response_key=a.response_key
        )
        target = Path(a.join_output)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, delimiter=CSV_DELIMITER)
            writer.writeheader()
            writer.writerows(joined)
    print(json.dumps(report, indent=2))
    if report["unmatched_response_records"] or report["blank_email_foreign_keys"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
