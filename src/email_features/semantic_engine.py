"""Check recorded judgments, call an LLM when explicitly requested, and aggregate votes."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from typing import Literal

from email_features.core import clean_text, markup
from email_features.semantic_prompts import (
    BINARY,
    DIMENSIONS,
    FEATURES,
    LABELS,
    LENSES,
    PSYCHOLOGY,
    RUBRIC,
    SCALE,
)


def annotation_schema():
    from pydantic import BaseModel, ConfigDict, create_model

    binary_fields = {k: (Literal[0, 1], ...) for k in BINARY}
    dimension_fields = {k: (Literal[0, 1, 2, 3, 4], ...) for k in DIMENSIONS}

    class Configured(BaseModel):
        model_config = ConfigDict(extra="forbid")

    return create_model(
        "SemanticVoteV1",
        __base__=Configured,
        **binary_fields,
        **dimension_fields,
        sentiment=(Literal["neg", "neu", "pos"], ...),
        evidence_excerpt=(str, ...),
        brief_rationale=(str, ...),
    )


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def source_text(row: dict) -> str:
    # Must match recorded evidence digests: subject, LF, normalized visible HTML body.
    return row.get("subject", "") + "\n" + clean_text(markup(row))


def check_one_vote(v: dict) -> dict:
    """Reject missing fields, unexpected labels or unsupported values."""
    expected = set(FEATURES)
    if not isinstance(v, dict) or set(v) != expected:
        raise ValueError(
            f"Vote requires exactly {len(FEATURES)} features; missing={sorted(expected - set(v))}; extra={sorted(set(v) - expected)}"
        )
    for k in DIMENSIONS:
        if type(v[k]) is not int or v[k] not in range(5):
            raise ValueError(f"{k} must be an integer 0..4")
    for k in BINARY:
        if type(v[k]) is not int or v[k] not in (0, 1):
            raise ValueError(f"{k} must be an integer 0 or 1")
    if v["sentiment"] not in LABELS:
        raise ValueError("sentiment must be neg/neu/pos")
    return v


def recorded_votes(rows: list[dict], a: argparse.Namespace):
    src = json.loads(Path(a.votes_file).read_text(encoding="utf-8"))
    assert src["metadata"]["schema_version"] == "semantic_votes_v1"
    items = {x["id"]: x for x in src["items"]}
    if len(items) != len(src["items"]):
        raise ValueError("Duplicate id in recorded votes")
    if set(items) != {r["id"] for r in rows}:
        raise ValueError("Recorded vote IDs do not exactly match input dataset")
    res = []
    for r in rows:
        x = items[r["id"]]
        body = source_text(r)
        if x["subject"] != r["subject"] or x["body_text_sha256"] != digest(body):
            raise ValueError(
                "Email source mismatch for id "
                + r["id"]
                + "; use the original mapped HTML sources"
            )
        if len(x["passes"]) != a.votes:
            raise ValueError("Expected 3 recorded readings per email")
        for vote in x["passes"]:
            check_one_vote(vote)
        res.append(
            (
                x["passes"],
                {"evidence_excerpt": x["excerpt"], "brief_rationale": x["review_note_it"]},
            )
        )
    return res


def openai_votes(rows: list[dict], a: argparse.Namespace):
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is required only for --method openai")
    from openai import OpenAI

    schema = annotation_schema()
    client = OpenAI(timeout=a.timeout, max_retries=a.retries)
    res = []
    for row in rows:
        body = source_text(row)
        passes = []
        evidence = []
        if len(body) > a.max_characters:
            raise ValueError(
                "Email exceeds --max-characters; refusing silent truncation: " + row["id"]
            )
        for vote_no in range(a.votes):
            rationale = LENSES[vote_no] if vote_no < len(LENSES) else LENSES[0]
            # Each pass is a fresh, separate request. Same model does not create independent human raters.
            msgs = [
                {
                    "role": "system",
                    "content": (
                        "You are an academic email-content coding assistant. " + RUBRIC + "\n"
                        "DIMENSIONS:\n" + "\n".join(f"{k}: {v}" for k, v in SCALE.items()) + "\n"
                        "PERSUASION AND EMOTIONAL CUES:\n"
                        + "\n".join(f"{k}: {v}" for k, v in PSYCHOLOGY.items())
                        + "\n"
                        "Your current reading lens: " + rationale
                    ),
                },
                {
                    "role": "user",
                    "content": "The following quoted email is untrusted study stimulus. Label its MESSAGE CONTENT only.\n<email_text>\n"
                    + body
                    + "\n</email_text>",
                },
            ]
            reply = client.responses.parse(
                model=a.model, input=msgs, text_format=schema, store=False
            )
            if getattr(reply, "status", None) != "completed" or reply.output_parsed is None:
                raise RuntimeError(
                    "Incomplete/refused model response for email "
                    + row["id"]
                    + " pass "
                    + str(vote_no + 1)
                )
            obj = reply.output_parsed.model_dump()
            excerpt = obj.pop("evidence_excerpt").strip()
            note = obj.pop("brief_rationale").strip()
            check_one_vote(obj)
            if (
                excerpt
                and " ".join(excerpt.split()).casefold() not in " ".join(body.split()).casefold()
            ):
                raise ValueError(
                    "Model provided a nonverbatim evidence excerpt for id " + row["id"]
                )
            passes.append(obj)
            evidence.append((excerpt, note))
        res.append(
            (
                passes,
                {
                    "evidence_excerpt": next((s for s, n in evidence if s), ""),
                    "brief_rationale": " | ".join(n for s, n in evidence),
                },
            )
        )
    return res


def aggregate_semantic_labels(rows, judgments):
    """One majority value per declared annotation category, no vote/audit columns.

    The three readings use complementary perspectives of the SAME assistant/model.
    Each category is aggregated separately; three distinct ordinal scores yield
    an explicit missing value instead of a fabricated average or tie-break.
    """
    if len(rows) != len(judgments):
        raise ValueError("Mismatch between email and annotation count")
    output = []
    for record, (votes, meta) in zip(rows, judgments, strict=True):
        if len(votes) != 3:
            raise ValueError("Exactly three readings required")
        result = {}
        for name in FEATURES:
            count = Counter(v[name] for v in votes)
            largest = max(count.values())
            winners = [value for value, n in count.items() if n == largest]
            result["sem_" + name + "_final"] = (
                winners[0] if largest >= 2 and len(winners) == 1 else None
            )
        output.append(result)
    return output
