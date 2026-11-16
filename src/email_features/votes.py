"""What every vote of the semantic annotation has in common: the rated text and the allowed values."""

from email_features.html_text import clean_text
from email_features.semantic_prompts import BINARY, DIMENSIONS, FEATURES, LABELS


def source_text(row):
    """The text that is rated: subject, a line feed, then the normalized visible HTML body.

    Must match the digests of the recorded evidence.
    """
    return row.get("subject", "") + "\n" + clean_text(row["html"])


def check_one_vote(vote):
    """Reject missing fields, unexpected labels or unsupported values."""
    expected = set(FEATURES)
    if not isinstance(vote, dict) or set(vote) != expected:
        raise ValueError(
            f"Vote requires exactly {len(FEATURES)} features; "
            f"missing={sorted(expected - set(vote))}; extra={sorted(set(vote) - expected)}"
        )
    for name in DIMENSIONS:
        if type(vote[name]) is not int or vote[name] not in range(5):
            raise ValueError(f"{name} must be an integer 0..4")
    for name in BINARY:
        if type(vote[name]) is not int or vote[name] not in (0, 1):
            raise ValueError(f"{name} must be an integer 0 or 1")
    if vote["sentiment"] not in LABELS:
        raise ValueError("sentiment must be neg/neu/pos")
    return vote
