"""Authoritative ordered schema of the published email-feature table."""

import json

from email_features.files import RESOURCES, write_json

ENTRIES = json.loads((RESOURCES / "feature_catalog.json").read_text("utf-8"))
COLUMNS = [entry["name"] for entry in ENTRIES]
FAMILIES = {}
for entry in ENTRIES:
    FAMILIES.setdefault(entry["family"], []).append(entry["name"])
assert len(COLUMNS) == len(set(COLUMNS))


def write_family(path, family, rows, results):
    """Write the values of a feature family: one record per email with exactly the declared columns."""
    if len(results) != len(rows):
        raise AssertionError(f"Family changed row count: {family}")
    declared = set(FAMILIES[family])
    for values in results:
        if set(values) != declared:
            raise AssertionError(f"Unexpected fields from {family}: {set(values) ^ declared}")
    write_json(
        path,
        [{"id": row["id"], "values": values} for row, values in zip(rows, results, strict=True)],
    )
