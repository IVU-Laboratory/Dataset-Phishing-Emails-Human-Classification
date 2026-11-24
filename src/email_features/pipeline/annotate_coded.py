"""Produce four stimulus-design descriptors and 27 directly coded cues for all emails.

The released pipeline uses `source` to replay values from the study CSV.
Optional `recorded` and `llm` modes use model-proposal readings, and `none`
leaves labels missing. These optional modes are not the release acquisition route.
"""

import argparse

from email_features import coded
from email_features.files import read_json, write_json
from email_features.llm import add_arguments, config_from
from email_features.voting import agreement, labels_document, write_journal


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with one set of coded labels per email")
    parser.add_argument("--method", choices=["source", "recorded", "llm", "none"], required=True)
    parser.add_argument(
        "--votes-file", help="Recorded coded votes (required for --method recorded)"
    )
    parser.add_argument("--votes-output", help="New votes file (required for --method llm)")
    parser.add_argument("--max-characters", type=int, required=True)
    add_arguments(parser)
    args = parser.parse_args(argv)
    llm = config_from(args, parser)
    if args.method == "recorded" and not args.votes_file:
        parser.error("--votes-file is required for --method recorded")
    if args.method == "llm" and not (llm.model and args.votes_output):
        parser.error("--model and --votes-output are required for --method llm")
    if args.max_characters <= 0:
        parser.error("--max-characters must be positive")

    rows = read_json(args.emails_json)["rows"]
    counts = None
    if args.method == "source":
        labels = coded.source_labels(rows)
    elif args.method == "none":
        labels = coded.empty_labels(rows)
    else:
        if args.method == "recorded":
            items = coded.recorded_items(rows, args.votes_file)
        else:
            items = coded.model_items(rows, llm, args.max_characters)
            write_journal(args.votes_output, coded.journal(items, llm))
        labels, counts = coded.labels(items), agreement(items, coded.CODED_NAMES)
    write_json(args.output_json, labels_document(rows, labels, counts))


if __name__ == "__main__":
    main()
