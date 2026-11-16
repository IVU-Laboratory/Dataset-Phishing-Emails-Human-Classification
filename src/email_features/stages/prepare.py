"""Stage `prepare`: read the study CSV and resolve each email ID to its source HTML."""

import argparse

from email_features.config import SourceConfig
from email_features.input_sources import resolve_explicit_sources
from email_features.interim import sha256_of, write_json
from email_features.paths import DATA_EXTERNAL
from email_features.tables import read_rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input_csv", help="Study CSV containing id, subject, content and other study fields"
    )
    parser.add_argument("output_json", help="Interim JSON with the resolved email rows")
    parser.add_argument(
        "--source",
        choices=["zip", "csv"],
        default="zip",
        help="Use mapped source HTMLs, or the CSV content field",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--html-zip", help="HTML archive when --source zip")
    group.add_argument("--html-dir", help="Directory of HTMLs when --source zip")
    parser.add_argument(
        "--html-map",
        default=str(DATA_EXTERNAL / "html_mapping.csv"),
        help="Explicit id-to-HTML mapping",
    )
    parser.add_argument("--mapping-min-similarity", type=float, default=0.80)
    parser.add_argument(
        "--mapping-ngram-min",
        type=int,
        default=3,
        help="Smallest character n-gram of the source-similarity check",
    )
    parser.add_argument(
        "--mapping-ngram-max",
        type=int,
        default=5,
        help="Largest character n-gram of the source-similarity check",
    )
    parser.add_argument(
        "--wrapper-slack-chars",
        type=int,
        default=150,
        help="Extra characters allowed when stripping an embedded mail-client header",
    )
    parser.add_argument(
        "--max-html-bytes", type=int, default=10_000_000, help="Maximum size of one HTML file"
    )
    parser.add_argument(
        "--max-archive-bytes",
        type=int,
        default=100_000_000,
        help="Maximum uncompressed size of the HTML archive",
    )
    args = parser.parse_args(argv)
    if args.source == "zip" and not (args.html_zip or args.html_dir):
        parser.error("Provide --html-zip or --html-dir for --source zip")

    rows = read_rows(args.input_csv)
    if not all(row.get("id") for row in rows) or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Every email needs a unique nonempty id")
    if "html" in rows[0]:
        raise ValueError(
            "The study CSV has an `html` column, which prepare uses for the email HTML"
        )
    config = SourceConfig(
        source=args.source,
        html_zip=args.html_zip,
        html_dir=args.html_dir,
        html_map=args.html_map,
        source_mapping_min_similarity=args.mapping_min_similarity,
        source_mapping_ngram_min=args.mapping_ngram_min,
        source_mapping_ngram_max=args.mapping_ngram_max,
        wrapper_slack_chars=args.wrapper_slack_chars,
        max_html_bytes=args.max_html_bytes,
        max_archive_bytes=args.max_archive_bytes,
    )
    if config.source == "zip":
        resolve_explicit_sources(rows, config)
    else:
        for row in rows:
            row["html"] = row["content"]
    sources = {
        "csv_sha256": sha256_of(args.input_csv),
        "html_archive_sha256": sha256_of(args.html_zip) if args.html_zip else None,
    }
    write_json(args.output_json, {"sources": sources, "rows": rows})


if __name__ == "__main__":
    main()
