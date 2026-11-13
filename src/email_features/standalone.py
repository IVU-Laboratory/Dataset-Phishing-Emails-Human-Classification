"""Uniform command-line runner for a single feature module (input CSV, output CSV)."""

import argparse
import importlib
from pathlib import Path

from email_features.core import Config, read_csv, write_csv
from email_features.feature_spec import FAMILIES, MODULES
from email_features.input_sources import resolve_explicit_sources
from email_features.paths import DATA_EXTERNAL


def main(module_name=None):
    p = argparse.ArgumentParser(description="Add exactly one conceptual feature family to a CSV")
    p.add_argument("input_csv")
    p.add_argument("output_csv")
    p.add_argument("--source", choices=("csv", "zip"), default="csv")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--html-zip")
    source.add_argument("--html-dir")
    p.add_argument("--html-map", default=str(DATA_EXTERNAL / "html_mapping.csv"))
    p.add_argument(
        "--semantic-method", choices=("none", "static", "recorded", "openai"), default="static"
    )
    p.add_argument("--votes-file", default=str(DATA_EXTERNAL / "semantic_votes.json"))
    p.add_argument("--model")
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--retries", type=int, default=2)
    p.add_argument("--max-characters", type=int, default=30000)
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args()
    if not module_name:
        raise ValueError("Module name required")
    if a.source == "zip" and not (a.html_zip or a.html_dir):
        p.error("Provide --html-zip or --html-dir for --source zip")
    if a.semantic_method == "openai" and not a.model:
        p.error("An API model is required for --semantic-method openai")
    if Path(a.input_csv).resolve() == Path(a.output_csv).resolve():
        p.error("Input and output must differ")
    rows, _columns, _delimiter = read_csv(a.input_csv)
    cfg = Config(
        source=a.source,
        html_zip=a.html_zip,
        html_dir=a.html_dir,
        html_map=a.html_map,
        source_mapping_min_similarity=0.80,
    )
    for key in ("semantic_method", "votes_file", "model", "timeout", "retries", "max_characters"):
        setattr(cfg, key, getattr(a, key))
    if a.source == "zip":
        resolve_explicit_sources(rows, cfg)
    mod = importlib.import_module(module_name)
    output = mod.compute(rows, cfg)
    names = [n for f in FAMILIES if MODULES[f] == module_name for n in FAMILIES[f]]
    if len(output) != len(rows) or any(set(x) != set(names) for x in output):
        raise ValueError("Invalid feature extraction schema")
    fieldnames = ["id"] + [name for name in names if name != "id"]
    if len(fieldnames) != len(set(fieldnames)):
        raise ValueError("Duplicate fields in module output")
    output_rows = [
        {"id": row.get("id"), **values} for row, values in zip(rows, output, strict=True)
    ]
    write_csv(a.output_csv, output_rows, fieldnames, overwrite=a.overwrite)
    print(
        f"{len(rows)} rows; exported {len(fieldnames) - 1} category values and email ID from {module_name}"
    )
