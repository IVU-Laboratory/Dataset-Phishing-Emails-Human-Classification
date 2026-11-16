"""Stage `assemble`: merge the per-family interim files into the published CSV."""

import argparse
from pathlib import Path

import pandas as pd

from email_features.config import FLOAT_PRECISION
from email_features.feature_spec import COLUMNS, family_modules, module_columns
from email_features.feature_table import write_feature_csv
from email_features.interim import read_json, write_json


def assemble(features_dir, email_ids):
    """One table with a row per email and the published columns, from the per-family interim files.

    Every family must list exactly the prepared emails, in their order.
    """
    families = []
    for name in family_modules():
        records = read_json(Path(features_dir) / f"{name}.json")
        if [record["id"] for record in records] != email_ids:
            raise AssertionError(f"Email order or identity differs in {name}")
        declared = set(module_columns(name))
        for record in records:
            if set(record["values"]) != declared:
                raise AssertionError(
                    f"Unexpected fields from {name}: {set(record['values']) ^ declared}"
                )
        # dtype=object keeps ints as ints and None as None (pandas would make floats and NaN)
        families.append(pd.DataFrame([record["values"] for record in records], dtype=object))
    table = pd.concat(families, axis=1)
    if table.columns.duplicated().any():
        raise AssertionError("Feature overlap between families")
    if set(table.columns) != set(COLUMNS):
        raise AssertionError("Missing fields: " + str(set(table.columns) ^ set(COLUMNS)))
    return table[COLUMNS]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features_dir", help="Directory with one interim JSON per feature family")
    parser.add_argument(
        "output_csv", help="Comma-delimited UTF-8 CSV with the published feature order"
    )
    parser.add_argument(
        "--emails", required=True, help="Interim JSON written by the prepare stage"
    )
    parser.add_argument(
        "--labels", required=True, help="Interim JSON written by the annotate stage"
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Interim JSON to write: source hashes and vote agreement, for the validate stage",
    )
    parser.add_argument(
        "--float-precision",
        type=int,
        default=FLOAT_PRECISION,
        help="Decimal places kept for floating-point values",
    )
    args = parser.parse_args(argv)
    emails = read_json(args.emails)
    table = assemble(args.features_dir, [row["id"] for row in emails["rows"]])
    write_feature_csv(
        args.output_csv, table.to_dict("records"), COLUMNS, precision=args.float_precision
    )
    write_json(
        args.manifest,
        {"sources": emails["sources"], "agreement": read_json(args.labels)["agreement"]},
    )


if __name__ == "__main__":
    main()
