"""Stage `annotate`: produce the shared contextual semantic labels for all emails."""

import argparse

from email_features.annotation import annotate
from email_features.config import AnnotationConfig
from email_features.interim import read_json, write_json
from email_features.paths import DATA_EXTERNAL


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by the prepare stage")
    parser.add_argument(
        "output_json", help="Interim JSON with one set of contextual labels per email"
    )
    parser.add_argument(
        "--method", choices=["recorded", "openai", "static", "none"], default="recorded"
    )
    parser.add_argument("--votes-file", default=str(DATA_EXTERNAL / "semantic_votes.json"))
    parser.add_argument(
        "--model", help="OpenAI API model identifier (required for --method openai)"
    )
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--max-characters", type=int, default=30000)
    args = parser.parse_args(argv)
    if args.method == "openai" and not args.model:
        parser.error("--model is required for API annotation")
    if args.retries < 0 or args.timeout <= 0 or args.max_characters <= 0:
        parser.error("Invalid API parameters")

    rows = read_json(args.emails_json)["rows"]
    config = AnnotationConfig(
        method=args.method,
        votes_file=args.votes_file,
        model=args.model,
        timeout=args.timeout,
        retries=args.retries,
        max_characters=args.max_characters,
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
