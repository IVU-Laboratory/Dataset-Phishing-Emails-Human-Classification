"""Recorded coded readings: check them against the emails they were made for."""

import json
from pathlib import Path

from email_features.coded_votes import check_one_vote, source_sha256
from email_features.semantic_prompts import READINGS


def recorded_votes(rows, votes_file):
    """The `coded_votes_v1` document, refusing records made for a different email text."""
    if not votes_file or not Path(votes_file).exists():
        raise FileNotFoundError("Provide a model-vote record with --votes-file")
    document = json.loads(Path(votes_file).read_text(encoding="utf-8"))
    if document["metadata"]["schema_version"] != "coded_votes_v1":
        raise ValueError("Unsupported recorded coded votes schema")
    items = {item["id"]: item for item in document["items"]}
    if len(items) != len(document["items"]):
        raise ValueError("Duplicate id in recorded coded votes")
    if set(items) != {row["id"] for row in rows}:
        raise ValueError("Recorded coded vote IDs do not exactly match input dataset")
    for row in rows:
        item = items[row["id"]]
        if item["subject"] != row["subject"] or item["source_sha256"] != source_sha256(row):
            raise ValueError("Email source mismatch for coded votes of id " + row["id"])
        if len(item["passes"]) != READINGS:
            raise ValueError(f"Expected {READINGS} recorded readings per email")
        for vote in item["passes"]:
            check_one_vote(vote)
    return document
