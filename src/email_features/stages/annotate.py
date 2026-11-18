"""Stage `annotate`: produce the shared contextual semantic labels for all emails."""

import argparse

from email_features.annotation import annotate
from email_features.config import AnnotationConfig
from email_features.interim import read_json, write_json
from email_features.llm import add_arguments, config_from
from email_features.paths import DATA_EXTERNAL


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by the prepare stage")
    parser.add_argument(
        "output_json", help="Interim JSON with one set of contextual labels per email"
    )
    parser.add_argument(
        "--method", choices=["recorded", "llm", "static", "none"], default="recorded"
    )
    parser.add_argument("--votes-file", default=str(DATA_EXTERNAL / "semantic_votes.json"))
    parser.add_argument(
        "--votes-output", help="New file for the model readings (required for --method llm)"
    )
    parser.add_argument("--max-characters", type=int, default=120000)
    add_arguments(parser)
    args = parser.parse_args(argv)
    llm = config_from(args, parser)
    if args.method == "llm" and not (llm.model and args.votes_output):
        parser.error("--model and --votes-output are required for --method llm")
    if args.max_characters <= 0:
        parser.error("--max-characters must be positive")

    rows = read_json(args.emails_json)["rows"]
    config = AnnotationConfig(
        method=args.method,
        votes_file=args.votes_file,
        votes_output=args.votes_output or None,
        max_characters=args.max_characters,
        llm=llm,
    )
    labels, agreement = annotate(rows, config)
    write_json(
        args.output_json,
        {
            "agreement": agreement,
            "labels": [
                {"id": row["id"], "values": values}
                for row, values in zip(rows, labels, strict=True)
            ],
        },
    )


if __name__ == "__main__":
    main()
