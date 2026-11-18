"""Command line of one feature family, called from the `__main__` block of each feature module.

    python -m email_features.features.urls data/interim/emails.json data/interim/features/urls.json
    python -m email_features.features.persuasion data/interim/semantic_labels.json out.json
    python -m email_features.features.context emails.json data/interim/coded_labels.json out.json

The input is what the upstream DVC stage wrote: the prepared emails or, for the contextual families,
the annotation labels. The `context` and `annotated_cues` families also read the coded labels.
The output is an interim file with the `id` and the family's values of each email.
"""

import argparse
from pathlib import Path

from email_features.feature_spec import CODED, SEMANTIC, check_family_output
from email_features.interim import read_json, write_json


def run(name, compute, argv=None):
    """Run one feature family.

    `compute` takes the emails (or, for contextual families, the labels). The coded families take
    the emails and the coded labels.
    """
    parser = argparse.ArgumentParser(
        description=f"Compute the `{name}` feature family",
        epilog=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="Interim JSON from the upstream stage")
    if name in CODED:
        parser.add_argument("coded_labels", help="Interim JSON written by the code_annotate stage")
    parser.add_argument("output", help="Interim JSON with the values of the family for each email")
    args = parser.parse_args(argv)
    if Path(args.input).resolve() == Path(args.output).resolve():
        parser.error("Input and output must differ")

    if name in SEMANTIC:
        records = read_json(args.input)["labels"]
        ids, data = [record["id"] for record in records], [record["values"] for record in records]
    else:
        data = read_json(args.input)["rows"]
        ids = [row["id"] for row in data]
    if name in CODED:
        coded = read_json(args.coded_labels)["labels"]
        if [record["id"] for record in coded] != ids:
            raise AssertionError("Coded labels differ from the emails in order or identity")
        results = compute(data, [record["values"] for record in coded])
    else:
        results = compute(data)
    check_family_output(name, ids, results)
    write_json(
        args.output,
        [
            {"id": email_id, "values": values}
            for email_id, values in zip(ids, results, strict=True)
        ],
    )
