"""Assemble the published email table from the labels and the feature families.

The columns are the study context (with four categorical judgments from the coded labels), the 27
annotated cues (the remaining coded labels), the six computed feature families and the 23
contextual semantic labels, in the order of the feature catalog. Also writes the manifest that
carries the source hashes and the vote agreement on to the validation step.
"""

import argparse
from pathlib import Path

import pandas as pd

from email_features.catalog import COLUMNS, FAMILIES
from email_features.coded import CATEGORICAL
from email_features.files import read_json, write_feature_csv, write_json

COMPUTED = ("text", "html", "urls", "lexical", "readability", "sentiment")
CONTEXT = FAMILIES["Email context and experimental labels"]
MISSING = (None, "", "NULL", "null", "NaN")
INTEGER_FIELDS = ("phishing", "counterpart", "counterpart_email_id")


def parse(key, raw):
    """A study field of the email row: missing markers become None, flags and ids integers."""
    if raw in MISSING:
        return None
    if key in INTEGER_FIELDS:
        try:
            return int(raw)
        except (ValueError, TypeError):
            return raw
    return raw


def values_of(records, ids, source):
    """The `values` of every record, checking that they list exactly the emails, in order."""
    if [record["id"] for record in records] != ids:
        raise AssertionError(f"Email order or identity differs in {source}")
    return [record["values"] for record in records]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features_dir", help="Directory with one interim JSON per computed family")
    parser.add_argument("output_csv", help="Comma-delimited UTF-8 CSV in the catalog order")
    parser.add_argument("--emails", required=True, help="Interim JSON written by prepare_emails")
    parser.add_argument(
        "--semantic-labels", required=True, help="Interim JSON written by annotate_semantic"
    )
    parser.add_argument(
        "--coded-labels", required=True, help="Interim JSON written by annotate_coded"
    )
    parser.add_argument("--manifest", required=True, help="Interim JSON to write for validation")
    parser.add_argument("--float-precision", type=int, required=True)
    args = parser.parse_args(argv)

    emails = read_json(args.emails)
    rows = emails["rows"]
    ids = [row["id"] for row in rows]
    semantic = read_json(args.semantic_labels)
    coded = values_of(read_json(args.coded_labels)["labels"], ids, args.coded_labels)

    # The released `content` is the HTML that the whole pipeline uses, not the study CSV field.
    context = [
        {
            key: values[key]
            if key in CATEGORICAL
            else parse(key, row["html"] if key == "content" else row.get(key))
            for key in CONTEXT
        }
        for row, values in zip(rows, coded, strict=True)
    ]
    cues = [
        {key: value for key, value in values.items() if key not in CATEGORICAL} for values in coded
    ]
    families = [context, cues]
    for name in COMPUTED:
        path = Path(args.features_dir) / f"{name}.json"
        families.append(values_of(read_json(path), ids, path))
    families.append(values_of(semantic["labels"], ids, args.semantic_labels))

    # dtype=object keeps ints as ints and None as None (pandas would make floats and NaN)
    table = pd.concat([pd.DataFrame(values, dtype=object) for values in families], axis=1)
    if table.columns.duplicated().any():
        raise AssertionError("Feature overlap between families")
    if set(table.columns) != set(COLUMNS):
        raise AssertionError("Missing fields: " + str(set(table.columns) ^ set(COLUMNS)))
    write_feature_csv(
        args.output_csv, table[COLUMNS].to_dict("records"), COLUMNS, args.float_precision
    )
    write_json(args.manifest, {"sources": emails["sources"], "agreement": semantic["agreement"]})


if __name__ == "__main__":
    main()
