"""Extract documented features from HTML email stimuli into a single comma-delimited UTF-8 CSV."""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import math
from pathlib import Path
import platform

from email_features.core import CSV_DELIMITER, FLOAT_PRECISION, Config, read_csv, sha256
from email_features.feature_spec import COLUMNS, FAMILIES, MODULES
from email_features.input_sources import resolve_explicit_sources
from email_features.paths import DATA_EXTERNAL, DATA_RAW


def arguments(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "input_csv",
        help="Semicolon/comma CSV containing id, subject, content and other optional study fields",
    )
    p.add_argument(
        "output_csv", help="Semicolon-delimited UTF-8 CSV with the published feature order"
    )
    p.add_argument(
        "--source",
        choices=["zip", "csv"],
        default="zip",
        help="Use mapped source HTMLs, or the CSV content field",
    )
    source = p.add_mutually_exclusive_group()
    source.add_argument("--html-zip", help="HTML archive when --source zip")
    source.add_argument("--html-dir", help="Directory of HTMLs when --source zip")
    p.add_argument(
        "--html-map",
        default=str(DATA_EXTERNAL / "html_mapping.csv"),
        help="Explicit id-to-HTML mapping",
    )
    p.add_argument(
        "--semantic-method",
        choices=["recorded", "openai", "static", "none"],
        default="recorded",
        help="Recorded ratings, API ratings, or blank contextual labels",
    )
    p.add_argument("--votes-file", default=str(DATA_EXTERNAL / "semantic_votes.json"))
    p.add_argument(
        "--model", help="OpenAI API model identifier (required for --semantic-method openai)"
    )
    p.add_argument("--timeout", type=float, default=120.0)
    p.add_argument("--retries", type=int, default=2)
    p.add_argument("--max-characters", type=int, default=30000)
    p.add_argument("--manifest", help="Optional run metadata JSON, stored outside the dataset")
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args(argv)
    if a.source == "zip" and not (a.html_zip or a.html_dir):
        a.html_zip = str(DATA_RAW / "emails.zip")
    if a.semantic_method == "openai" and not a.model:
        p.error("--model is required for API annotation")
    if a.retries < 0 or a.timeout <= 0 or a.max_characters <= 0:
        p.error("Invalid API parameters")
    targets = [Path(x).resolve() for x in [a.output_csv, a.manifest] if x]
    if len(targets) != len(set(targets)) or Path(a.input_csv).resolve() in targets:
        p.error("Input and outputs must be different paths")
    if not a.overwrite:
        for name in targets:
            if name.exists():
                p.error(f"Output already exists: {name} (use --overwrite)")
    return a


def export_csv(data, path, precision=FLOAT_PRECISION):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter=CSV_DELIMITER, extrasaction="raise")
        w.writeheader()
        for row in data:
            w.writerow(
                {
                    k: round(v, precision) if isinstance(v, float) else ("" if v is None else v)
                    for k, v in row.items()
                }
            )


def merge_family(output, rows, results, path):
    """Validate one family's results and merge them into the per-row output."""
    if len(results) != len(rows):
        raise AssertionError("Module changed row count: " + path)
    declared = [field for f in FAMILIES if MODULES[f] == path for field in FAMILIES[f]]
    for i, values in enumerate(results):
        if set(values) != set(declared):
            raise AssertionError(f"Unexpected fields from {path}: {set(values) ^ set(declared)}")
        if set(values) & set(output[i]):
            raise AssertionError("Feature overlap: " + path)
        output[i].update(values)
    return declared


def check_complete(output):
    for i, row in enumerate(output):
        if set(row) != set(COLUMNS):
            raise AssertionError("Missing fields: " + str(set(row) ^ set(COLUMNS)))
        for key, value in row.items():
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"Non-finite {key} at row {i}")


def extract(rows, cfg):
    output = [{} for _ in rows]
    processed = set()
    for family in FAMILIES:
        path = MODULES[family]
        if path in processed:
            continue
        processed.add(path)
        mod = importlib.import_module(path)
        results = mod.compute(rows, cfg)
        declared = merge_family(output, rows, results, path)
        print(f"{family} ({path}): {len(declared)} columns", flush=True)
    check_complete(output)
    return output


def main(argv=None):
    a = arguments(argv)
    rows, _, _ = read_csv(a.input_csv)
    if not all(x.get("id") for x in rows) or len({x["id"] for x in rows}) != len(rows):
        raise ValueError("Every email needs a unique nonempty id")
    cfg = Config(source=a.source, html_zip=a.html_zip, html_dir=a.html_dir, html_map=a.html_map)
    for name in ["semantic_method", "votes_file", "model", "timeout", "retries", "max_characters"]:
        setattr(cfg, name, getattr(a, name))
    if cfg.source == "zip":
        resolve_explicit_sources(rows, cfg)
    data = extract(rows, cfg)
    export_csv(data, a.output_csv)
    if a.manifest:
        doc = {
            "rows": len(data),
            "fields": len(COLUMNS),
            "categories": {g: len(v) for g, v in FAMILIES.items()},
            "input_sha256": sha256(Path(a.input_csv).read_bytes()),
            "semantic_method": a.semantic_method,
            "semantic_note": "Recorded three readings by one assistant are not independent human annotation.",
            "runtime_python": platform.python_version(),
            "output_csv_sha256": sha256(Path(a.output_csv).read_bytes()),
        }
        if a.html_zip:
            doc["html_zip_sha256"] = sha256(Path(a.html_zip).read_bytes())
        if a.semantic_method == "recorded":
            doc["semantic_votes_sha256"] = sha256(Path(a.votes_file).read_bytes())
        target = Path(a.manifest)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"Done: {len(data)} emails x {len(COLUMNS)} columns; CSV: {a.output_csv}")
    return data


def cli():
    main()


if __name__ == "__main__":
    cli()
