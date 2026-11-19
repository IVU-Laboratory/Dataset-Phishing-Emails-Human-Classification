"""Coded labels of the 31 judgment fields: the values of the study CSV, or three readings with a majority kept.

Only model proposals are made here. Independent human labels and a consensus are acquired
separately by `email_features.tools.human_annotation_review`.
"""

from collections import Counter
import json
from pathlib import Path

from email_features.coded_prompts import CODED_NAMES, COUNT
from email_features.coded_votes_llm import llm_votes
from email_features.coded_votes_recorded import recorded_votes
from email_features.semantic_prompts import READINGS

MISSING = ("", "null", "nan", "none")


def source_annotations(rows):
    """The final (human-consensus) labels supplied with the study CSV. No model is run."""
    labels = []
    for row in rows:
        record = {}
        for name in CODED_NAMES:
            raw = row.get(name)
            if raw is None or str(raw).strip().lower() in MISSING:
                record[name] = None
            elif name in COUNT:
                try:
                    number = float(raw)
                    record[name] = int(number) if number.is_integer() else number
                except (TypeError, ValueError):
                    record[name] = raw
            else:
                # Categories and booleans keep the CSV encoding for reproducible comparisons
                record[name] = raw
        labels.append(record)
    return labels


def aggregate(rows, document):
    """One majority value per coded field; three different values give an explicit None."""
    items = {item["id"]: item for item in document["items"]}
    labels = []
    for row in rows:
        passes = items[row["id"]]["passes"]
        record = {}
        for name in CODED_NAMES:
            counts = Counter(vote[name] for vote in passes)
            largest = max(counts.values())
            winners = [value for value, count in counts.items() if count == largest]
            record[name] = winners[0] if largest >= 2 and len(winners) == 1 else None
        labels.append(record)
    return labels


def vote_agreement(document):
    """How often the three readings agree, counted over every email and coded field."""
    agreement = {"unanimous": 0, "two_of_three": 0, "no_majority": 0}
    for item in document["items"]:
        for name in CODED_NAMES:
            best = max(Counter(vote[name] for vote in item["passes"]).values())
            if best == READINGS:
                agreement["unanimous"] += 1
            elif best == 2:
                agreement["two_of_three"] += 1
            else:
                agreement["no_majority"] += 1
    return agreement


def annotate(rows, config):
    """(labels, agreement): one record of the 31 coded values per email, and the vote agreement.

    The agreement is None when the method makes no readings (`source`, `none`).
    """
    if config.method == "source":
        return source_annotations(rows), None
    if config.method == "none":
        return [{name: None for name in CODED_NAMES} for _ in rows], None
    if config.method == "recorded":
        document = recorded_votes(rows, config.votes_file)
    elif config.method == "llm":
        document = llm_votes(rows, config)
        destination = Path(config.votes_output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as file:
            json.dump(document, file, ensure_ascii=False, indent=2)
    else:
        raise ValueError("Unknown coded annotation method: " + config.method)
    return aggregate(rows, document), vote_agreement(document)
