"""What the semantic and the coded annotation have in common.

Each email is read three times, once per lens, and the majority of every field is kept. Readings
are either replayed from a recorded votes file, checked against the emails they were made for, or
requested from a language model. Repeated lenses with the same model are NOT independent human
annotators.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path

from tqdm import tqdm

from email_features.llm import describe, make_client, structured_reply

READINGS = 3  # separate readings (lenses) of each email
LENSES = (
    "Holistic: judge the full message and its communicative intent, without judging whether it is phishing.",
    "Conservative: require explicit textual evidence; avoid equating deadlines with scarcity or brands with authority.",
    "Contextual: consider message and recipient circumstances that are actually specified; avoid external assumptions.",
)
assert len(LENSES) == READINGS


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def majority(passes, fields):
    """{field: value given by at least two readings}; three different values give an explicit None."""
    record = {}
    for name in fields:
        counts = Counter(vote[name] for vote in passes)
        largest = max(counts.values())
        winners = [value for value, count in counts.items() if count == largest]
        record[name] = winners[0] if largest >= 2 and len(winners) == 1 else None
    return record


def agreement(items, fields):
    """How often the readings agree, counted over every email and field."""
    counts = {"unanimous": 0, "two_of_three": 0, "no_majority": 0}
    for item in items:
        for name in fields:
            best = max(Counter(vote[name] for vote in item["passes"]).values())
            if best == READINGS:
                counts["unanimous"] += 1
            elif best == 2:
                counts["two_of_three"] += 1
            else:
                counts["no_majority"] += 1
    return counts


def labels_document(rows, labels, agreement_counts):
    """The interim JSON of an annotation step: one record of labels per email, in order."""
    return {
        "agreement": agreement_counts,
        "labels": [
            {"id": row["id"], "values": values} for row, values in zip(rows, labels, strict=True)
        ],
    }


def recorded_items(rows, path, schema, digest_key, text_of, check_vote):
    """The items of a recorded votes file in the order of `rows`.

    Refuses a file of another schema, with other emails, or whose records were made for a
    different email text (the digest of the rated text must match).
    """
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document["metadata"]["schema_version"] != schema:
        raise ValueError(f"Unsupported recorded votes schema; expected {schema}")
    items = {item["id"]: item for item in document["items"]}
    if len(items) != len(document["items"]):
        raise ValueError("Duplicate id in recorded votes")
    if set(items) != {row["id"] for row in rows}:
        raise ValueError("Recorded vote IDs do not exactly match input dataset")
    ordered = []
    for row in rows:
        item = items[row["id"]]
        if item["subject"] != row["subject"] or item[digest_key] != digest(text_of(row)):
            raise ValueError(
                f"Email source mismatch for id {row['id']}; use the original mapped HTML sources"
            )
        if len(item["passes"]) != READINGS:
            raise ValueError(f"Expected {READINGS} recorded readings per email")
        for vote in item["passes"]:
            check_vote(vote)
        ordered.append(item)
    return ordered


def verbatim(excerpt, text):
    """Whether the excerpt is empty or occurs in the text, ignoring case and whitespace."""
    return not excerpt or " ".join(excerpt.split()).casefold() in " ".join(text.split()).casefold()


def model_readings(
    rows, *, text_of, system_prompt, user_prompt, schema, check_vote, llm, max_characters, desc
):
    """[(votes, [(excerpt, note)])] per email: one separate request per lens.

    The same model does not make independent raters of the separate requests.
    """
    client = make_client(llm)
    readings = []
    for row in tqdm(rows, desc=desc, unit="email"):
        text = text_of(row)
        if len(text) > max_characters:
            raise ValueError(
                "Email exceeds --max-characters; refusing silent truncation: " + row["id"]
            )
        votes = []
        evidence = []
        for number, lens in enumerate(LENSES, start=1):
            messages = [
                {"role": "system", "content": system_prompt(lens)},
                {"role": "user", "content": user_prompt(text)},
            ]
            reply = structured_reply(client, llm, messages, schema)
            if getattr(reply, "status", None) != "completed" or reply.output_parsed is None:
                raise RuntimeError(
                    f"Incomplete/refused model response for email {row['id']} pass {number}"
                )
            vote = reply.output_parsed.model_dump()
            excerpt = vote.pop("evidence_excerpt").strip()
            note = vote.pop("brief_rationale").strip()
            check_vote(vote)
            if not verbatim(excerpt, text):
                raise ValueError(
                    "Model provided a nonverbatim evidence excerpt for id " + row["id"]
                )
            votes.append(vote)
            evidence.append((excerpt, note))
        readings.append((votes, evidence))
    return readings


def journal_metadata(schema, llm):
    """The metadata every journal of new model readings starts with."""
    return {
        "schema_version": schema,
        "source": (
            "Language model API, separate requests to the SAME model, not three independent agents"
        ),
        **describe(llm),
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


def write_journal(path, document):
    """Write a new votes file; an existing file is never overwritten."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as file:
        json.dump(document, file, ensure_ascii=False, indent=2)
