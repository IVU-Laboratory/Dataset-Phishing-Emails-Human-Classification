"""Stage `code_annotate`: produce the 31 coded judgment labels of all emails."""

import argparse

from email_features.coded_annotation import annotate
from email_features.config import CodedConfig
from email_features.interim import read_json, write_json
from email_features.llm import add_arguments, config_from


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by the prepare stage")
    parser.add_argument("output_json", help="Interim JSON with one set of coded labels per email")
    parser.add_argument(
        "--method",
        choices=["source", "recorded", "llm", "none"],
        default="source",
        help="source = final consensus labels of the study CSV; recorded = replay --votes-file; llm = new readings",
    )
    parser.add_argument(
        "--votes-file", help="Recorded coded votes (required for --method recorded)"
    )
    parser.add_argument(
        "--votes-output", help="New file for the model readings (required for --method llm)"
    )
    parser.add_argument("--max-characters", type=int, default=120000)
    add_arguments(parser)
    args = parser.parse_args(argv)
    llm = config_from(args, parser)
    if args.method == "llm" and not (llm.model and args.votes_output):
        parser.error("--model and --votes-output are required for --method llm")
    if args.method == "recorded" and not args.votes_file:
        parser.error("--votes-file is required for --method recorded")
    if args.max_characters <= 0:
        parser.error("--max-characters must be positive")

    rows = read_json(args.emails_json)["rows"]
    config = CodedConfig(
        method=args.method,
        votes_file=args.votes_file or None,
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
