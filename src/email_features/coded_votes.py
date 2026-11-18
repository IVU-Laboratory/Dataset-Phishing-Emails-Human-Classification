"""What every vote of the coded annotation has in common: the rated text and the allowed values."""

from email_features.coded_prompts import BOOLEAN, CATEGORICAL, CODED_NAMES, COUNT
from email_features.html_text import clean_text
from email_features.votes_recorded import digest


def source_text(row):
    """The observable stimulus fields the model receives; never the ground truth or the labels.

    Must match the digests of the recorded votes.
    """
    return (
        f"DISPLAYED SENDER: {row.get('from_name') or ''} <{row.get('from_email') or ''}>\n"
        f"SUBJECT: {row.get('subject') or ''}\n"
        f"NORMALIZED VISIBLE BODY:\n{clean_text(row['html'])}\n"
        f"RAW HTML SOURCE:\n{row['html']}"
    )


def source_sha256(row):
    return digest(source_text(row))


def check_one_vote(vote):
    """Reject missing fields, unexpected categories or values of the wrong type. None is allowed."""
    if not isinstance(vote, dict) or set(vote) != set(CODED_NAMES):
        raise ValueError(f"Coded rating must cover exactly the {len(CODED_NAMES)} fields")
    for name in CODED_NAMES:
        value = vote[name]
        if value is None:
            continue
        if name in CATEGORICAL and value not in CATEGORICAL[name]:
            raise ValueError(f"Unrecognized category for {name}: {value!r}")
        if name in BOOLEAN and type(value) is not bool:
            raise ValueError(f"{name} must be bool or null, not {value!r}")
        if name in COUNT and (type(value) is not int or value < 0):
            raise ValueError(f"{name} must be a nonnegative integer or null, not {value!r}")
    return vote
