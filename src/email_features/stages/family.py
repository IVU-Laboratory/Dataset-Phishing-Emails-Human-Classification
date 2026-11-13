"""Stage `features`: compute exactly one feature family from the prepared emails."""

from __future__ import annotations

import argparse
import importlib

from email_features.core import Config
from email_features.feature_spec import FAMILIES, MODULES
from email_features.stages.interim import read_json, write_json

PACKAGE = "email_features.features."
SEMANTIC = {"semantic_dimensions", "persuasion", "emotions"}


def module_names():
    """Family module short names in published order."""
    names = []
    for module in MODULES.values():
        short = module.removeprefix(PACKAGE)
        if short not in names:
            names.append(short)
    return names


def compute_family(name, rows, cfg):
    module = PACKAGE + name
    if module not in MODULES.values():
        raise ValueError(f"Unknown feature family module: {name}")
    results = importlib.import_module(module).compute(rows, cfg)
    if len(results) != len(rows):
        raise AssertionError("Module changed row count: " + module)
    declared = [field for f in FAMILIES if MODULES[f] == module for field in FAMILIES[f]]
    for values in results:
        if set(values) != set(declared):
            raise AssertionError(f"Unexpected fields from {module}: {set(values) ^ set(declared)}")
    return results


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("family", help="Feature module short name, e.g. urls")
    p.add_argument("emails_json", help="Interim JSON written by the prepare stage")
    p.add_argument("output_json", help="Interim JSON with this family's values per email")
    p.add_argument(
        "--semantic-labels",
        help="Interim JSON written by the annotate stage (contextual families only)",
    )
    a = p.parse_args(argv)
    if a.family in SEMANTIC and not a.semantic_labels:
        p.error(f"--semantic-labels is required for the contextual family {a.family}")
    if a.family not in SEMANTIC and a.semantic_labels:
        p.error(f"--semantic-labels is only used by contextual families, not {a.family}")
    rows = read_json(a.emails_json)["rows"]
    cfg = Config()
    if a.family in SEMANTIC:
        # Reuse the shared batch cache of semantic_runtime.labels instead of annotating again.
        cfg._semantic_cache = (id(rows), read_json(a.semantic_labels))
    results = compute_family(a.family, rows, cfg)
    write_json(
        a.output_json,
        [{"id": row["id"], "values": values} for row, values in zip(rows, results, strict=True)],
    )
    print(f"{a.family}: {len(results)} emails -> {a.output_json}")


if __name__ == "__main__":
    main()
