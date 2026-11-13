"""Authoritative ordered schema for the published email-feature table."""

import json

from email_features.paths import RESOURCES

ENTRIES = json.loads((RESOURCES / "feature_catalog.json").read_text("utf-8"))
COLUMNS = [f["name"] for f in ENTRIES]
FAMILIES = {}
MODULES = {}
for f in ENTRIES:
    FAMILIES.setdefault(f["family"], []).append(f["name"])
    MODULES[f["family"]] = f["module"]
assert len(COLUMNS) == len(set(COLUMNS))
