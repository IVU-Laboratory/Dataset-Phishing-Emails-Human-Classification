"""One semantic annotation batch shared by all three contextual feature families.

A single batch contains three separate readings of each email, not one batch
per feature family. Cached only on the active extraction configuration object.
"""

from argparse import Namespace

from email_features.semantic_engine import aggregate_semantic_labels, openai_votes, recorded_votes
from email_features.semantic_prompts import FEATURES


def labels(rows, cfg):
    prior = getattr(cfg, "_semantic_cache", None)
    if prior is not None:
        source_id, values = prior
        if source_id != id(rows):
            raise ValueError("Semantic configuration reused with a different email batch")
        return values
    if cfg.semantic_method in ("static", "none"):
        result = [{"sem_" + key + "_final": None for key in FEATURES} for _ in rows]
    else:
        a = Namespace(
            votes_file=cfg.votes_file,
            votes=3,
            model=cfg.model,
            timeout=cfg.timeout,
            retries=cfg.retries,
            max_characters=cfg.max_characters,
        )
        if cfg.semantic_method == "recorded":
            triplets = recorded_votes(rows, a)
        elif cfg.semantic_method == "openai":
            triplets = openai_votes(rows, a)
        else:
            raise ValueError("Unknown semantic annotation method")
        result = aggregate_semantic_labels(rows, triplets)
    cfg._semantic_cache = (id(rows), result)
    return result
