"""Contextual semantic labels: three readings per email, the majority of each category kept."""

from collections import Counter
import json
from pathlib import Path

from email_features.semantic_prompts import FEATURES, READINGS
from email_features.votes_llm import llm_votes, vote_journal
from email_features.votes_recorded import recorded_votes


def aggregate_semantic_labels(rows, judgments):
    """One majority value per declared annotation category, no vote/audit columns.

    The three readings use complementary perspectives of the SAME assistant/model.
    Each category is aggregated separately; three distinct ordinal scores yield
    an explicit missing value instead of a fabricated average or tie-break.
    """
    if len(rows) != len(judgments):
        raise ValueError("Mismatch between email and annotation count")
    labels = []
    for votes, evidence in judgments:
        if len(votes) != READINGS:
            raise ValueError("Exactly three readings required")
        record = {}
        for name in FEATURES:
            counts = Counter(vote[name] for vote in votes)
            largest = max(counts.values())
            winners = [value for value, count in counts.items() if count == largest]
            record["sem_" + name + "_final"] = (
                winners[0] if largest >= 2 and len(winners) == 1 else None
            )
        labels.append(record)
    return labels


def vote_agreement(judgments):
    """How often the three readings agree, counted over every email and category.

    Returns {"unanimous", "two_of_three", "no_majority"}.
    """
    agreement = {"unanimous": 0, "two_of_three": 0, "no_majority": 0}
    for votes, _ in judgments:
        for name in FEATURES:
            best = max(Counter(vote[name] for vote in votes).values())
            if best == READINGS:
                agreement["unanimous"] += 1
            elif best == 2:
                agreement["two_of_three"] += 1
            else:
                agreement["no_majority"] += 1
    return agreement


def annotate(rows, config):
    """(labels, agreement): one record of 'sem_<name>_final' values per email, and the vote agreement.

    The agreement is None when the method makes no readings (`static`, `none`).
    """
    if config.method in ("static", "none"):
        return [{"sem_" + name + "_final": None for name in FEATURES} for _ in rows], None
    if config.method == "recorded":
        judgments = recorded_votes(rows, config.votes_file)
    elif config.method == "llm":
        judgments = llm_votes(rows, config)
        destination = Path(config.votes_output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as file:
            json.dump(vote_journal(rows, judgments, config), file, ensure_ascii=False, indent=2)
    else:
        raise ValueError("Unknown semantic annotation method")
    return aggregate_semantic_labels(rows, judgments), vote_agreement(judgments)
