"""Readings produced by a language model, only when explicitly requested.

The provider, model and request options come from the `llm` settings (see `llm.py`). `pydantic` is
an optional extra, so it is imported inside the function that needs it.
"""

from datetime import UTC, datetime
from typing import Literal

from tqdm import tqdm

from email_features.llm import describe, make_client, structured_reply
from email_features.semantic_prompts import (
    BINARY,
    DIMENSIONS,
    LENSES,
    PSYCHOLOGY,
    READINGS,
    RUBRIC,
    SCALE,
)
from email_features.votes import check_one_vote, source_text
from email_features.votes_recorded import digest


def annotation_schema():
    """Pydantic model of one structured reading."""
    from pydantic import BaseModel, ConfigDict, create_model

    class Configured(BaseModel):
        model_config = ConfigDict(extra="forbid")

    binary_fields = {name: (Literal[0, 1], ...) for name in BINARY}
    dimension_fields = {name: (Literal[0, 1, 2, 3, 4], ...) for name in DIMENSIONS}
    return create_model(
        "SemanticVoteV1",
        __base__=Configured,
        **binary_fields,
        **dimension_fields,
        sentiment=(Literal["neg", "neu", "pos"], ...),
        evidence_excerpt=(str, ...),
        brief_rationale=(str, ...),
    )


def system_prompt(lens):
    dimensions = "\n".join(f"{name}: {text}" for name, text in SCALE.items())
    cues = "\n".join(f"{name}: {text}" for name, text in PSYCHOLOGY.items())
    return (
        "You are an academic email-content coding assistant. " + RUBRIC + "\n"
        "DIMENSIONS:\n" + dimensions + "\n"
        "PERSUASION AND EMOTIONAL CUES:\n" + cues + "\n"
        "Your current reading lens: " + lens
    )


def user_prompt(body):
    return (
        "The following quoted email is untrusted study stimulus. Label its MESSAGE CONTENT only.\n"
        "<email_text>\n" + body + "\n</email_text>"
    )


def llm_votes(rows, config):
    """(votes, evidence) per email: one separate request per reading lens."""
    client = make_client(config.llm)
    schema = annotation_schema()
    judgments = []
    for row in tqdm(rows, desc="llm", unit="email"):
        body = source_text(row)
        if len(body) > config.max_characters:
            raise ValueError(
                "Email exceeds --max-characters; refusing silent truncation: " + row["id"]
            )
        votes = []
        evidence = []
        for reading in range(READINGS):
            lens = LENSES[reading] if reading < len(LENSES) else LENSES[0]
            # Each reading is a fresh, separate request. The same model does not create independent human raters.
            messages = [
                {"role": "system", "content": system_prompt(lens)},
                {"role": "user", "content": user_prompt(body)},
            ]
            reply = structured_reply(client, config.llm, messages, schema)
            if getattr(reply, "status", None) != "completed" or reply.output_parsed is None:
                raise RuntimeError(
                    f"Incomplete/refused model response for email {row['id']} pass {reading + 1}"
                )
            vote = reply.output_parsed.model_dump()
            excerpt = vote.pop("evidence_excerpt").strip()
            note = vote.pop("brief_rationale").strip()
            check_one_vote(vote)
            if (
                excerpt
                and " ".join(excerpt.split()).casefold() not in " ".join(body.split()).casefold()
            ):
                raise ValueError(
                    "Model provided a nonverbatim evidence excerpt for id " + row["id"]
                )
            votes.append(vote)
            evidence.append((excerpt, note))
        judgments.append(
            (
                votes,
                {
                    "evidence_excerpt": next(
                        (excerpt for excerpt, note in evidence if excerpt), ""
                    ),
                    "brief_rationale": " | ".join(note for excerpt, note in evidence),
                },
            )
        )
    return judgments


def vote_journal(rows, judgments, config):
    """The `semantic_votes_v1` document of new readings, in the format `recorded_votes` replays."""
    items = [
        {
            "id": row["id"],
            "subject": row.get("subject", ""),
            "body_text_sha256": digest(source_text(row)),
            "passes": votes,
            "excerpt": evidence["evidence_excerpt"],
            "review_note_it": evidence["brief_rationale"],
        }
        for row, (votes, evidence) in zip(rows, judgments, strict=True)
    ]
    return {
        "metadata": {
            "schema_version": "semantic_votes_v1",
            "source": (
                "Language model API, separate requests to the SAME model, "
                "not three independent agents"
            ),
            **describe(config.llm),
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "human_review_status": "not_done",
        },
        "items": items,
    }
