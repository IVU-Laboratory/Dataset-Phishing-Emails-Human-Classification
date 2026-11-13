"""Stage `annotate`: produce the shared contextual semantic labels for all emails."""

from __future__ import annotations

import argparse

from email_features.core import Config
from email_features.paths import DATA_EXTERNAL
from email_features.semantic_runtime import labels
from email_features.stages.interim import read_json, write_json


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("emails_json", help="Interim JSON written by the prepare stage")
    p.add_argument("output_json", help="Interim JSON with one set of contextual labels per email")
    p.add_argument(
        "--method", choices=["recorded", "openai", "static", "none"], default="recorded"
    )
    p.add_argument("--votes-file", default=str(DATA_EXTERNAL / "semantic_votes.json"))
    p.add_argument("--model", help="OpenAI API model identifier (required for --method openai)")
    p.add_argument("--timeout", type=float, default=120.0)
    p.add_argument("--retries", type=int, default=2)
    p.add_argument("--max-characters", type=int, default=30000)
    a = p.parse_args(argv)
    if a.method == "openai" and not a.model:
        p.error("--model is required for API annotation")
    if a.retries < 0 or a.timeout <= 0 or a.max_characters <= 0:
        p.error("Invalid API parameters")
    rows = read_json(a.emails_json)["rows"]
    cfg = Config(
        semantic_method=a.method,
        votes_file=a.votes_file,
        model=a.model,
        timeout=a.timeout,
        retries=a.retries,
        max_characters=a.max_characters,
    )
    result = labels(rows, cfg)
    write_json(a.output_json, result)
    print(f"Annotated {len(result)} emails ({a.method}) -> {a.output_json}")


if __name__ == "__main__":
    main()
