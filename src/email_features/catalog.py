"""Authoritative ordered schema for the published email-feature table."""

import json

from email_features.files import RESOURCES

PACKAGE = "email_features.features."
SEMANTIC = {"semantic_dimensions", "persuasion", "emotions"}
CODED = {"context", "annotated_cues"}  # also take the coded judgment labels

ENTRIES = json.loads((RESOURCES / "feature_catalog.json").read_text("utf-8"))
COLUMNS = [entry["name"] for entry in ENTRIES]
FAMILIES = {}
MODULES = {}
for entry in ENTRIES:
    FAMILIES.setdefault(entry["family"], []).append(entry["name"])
    MODULES[entry["family"]] = entry["module"]
assert len(COLUMNS) == len(set(COLUMNS))


def family_modules():
    """Short feature-module names (e.g. 'urls') in published order."""
    return list(dict.fromkeys(module.removeprefix(PACKAGE) for module in MODULES.values()))


def check_family_output(name, rows, results):
    """A family must return one record per email with exactly its declared columns."""
    if len(results) != len(rows):
        raise AssertionError(f"Module changed row count: {name}")
    declared = set(module_columns(name))
    for values in results:
        if set(values) != declared:
            raise AssertionError(f"Unexpected fields from {name}: {set(values) ^ declared}")


def module_columns(name):
    """Columns declared for a feature module, in catalog order."""
    return [
        column
        for family, columns in FAMILIES.items()
        if MODULES[family] == PACKAGE + name
        for column in columns
    ]
