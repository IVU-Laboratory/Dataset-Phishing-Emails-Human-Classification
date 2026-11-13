"""Stage `assemble`: merge the per-family interim files into the published CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

from email_features.core import FLOAT_PRECISION
from email_features.feature_spec import COLUMNS, FAMILIES, MODULES
from email_features.pipeline import check_complete, export_csv, merge_family
from email_features.stages.family import PACKAGE
from email_features.stages.interim import read_json


def assemble(rows, features_dir):
    output = [{} for _ in rows]
    processed = set()
    for family in FAMILIES:
        module = MODULES[family]
        if module in processed:
            continue
        processed.add(module)
        records = read_json(Path(features_dir) / (module.removeprefix(PACKAGE) + ".json"))
        if [r["id"] for r in records] != [row["id"] for row in rows]:
            raise AssertionError("Email order or identity differs in " + module)
        merge_family(output, rows, [r["values"] for r in records], module)
    check_complete(output)
    return output


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("emails_json", help="Interim JSON written by the prepare stage")
    p.add_argument("features_dir", help="Directory with one interim JSON per feature family")
    p.add_argument(
        "output_csv", help="Semicolon-delimited UTF-8 CSV with the published feature order"
    )
    p.add_argument(
        "--float-precision",
        type=int,
        default=FLOAT_PRECISION,
        help="Decimal places kept for floating-point values",
    )
    a = p.parse_args(argv)
    rows = read_json(a.emails_json)["rows"]
    data = assemble(rows, a.features_dir)
    export_csv(data, a.output_csv, a.float_precision)
    print(f"Done: {len(data)} emails x {len(COLUMNS)} columns; CSV: {a.output_csv}")


if __name__ == "__main__":
    main()
