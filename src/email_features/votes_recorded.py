"""Recorded readings: check them against the emails they were made for and return them as votes."""

import hashlib
import json
from pathlib import Path

from email_features.semantic_prompts import READINGS
from email_features.votes import check_one_vote, source_text


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def recorded_votes(rows, votes_file):
    """(votes, evidence) per email, refusing records that were made for a different email text."""
    recorded = json.loads(Path(votes_file).read_text(encoding="utf-8"))
    if recorded["metadata"]["schema_version"] != "semantic_votes_v1":
        raise ValueError("Unsupported recorded votes schema")
    items = {item["id"]: item for item in recorded["items"]}
    if len(items) != len(recorded["items"]):
        raise ValueError("Duplicate id in recorded votes")
    if set(items) != {row["id"] for row in rows}:
        raise ValueError("Recorded vote IDs do not exactly match input dataset")
    judgments = []
    for row in rows:
        item = items[row["id"]]
        if item["subject"] != row["subject"] or item["body_text_sha256"] != digest(
            source_text(row)
        ):
            raise ValueError(
                "Email source mismatch for id "
                + row["id"]
                + "; use the original mapped HTML sources"
            )
        if len(item["passes"]) != READINGS:
            raise ValueError(f"Expected {READINGS} recorded readings per email")
        for vote in item["passes"]:
            check_one_vote(vote)
        judgments.append(
            (
                item["passes"],
                {"evidence_excerpt": item["excerpt"], "brief_rationale": item["review_note_it"]},
            )
        )
    return judgments
