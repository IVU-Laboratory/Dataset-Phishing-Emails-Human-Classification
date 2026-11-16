"""Email identifier, sender and study-context fields supplied with each record."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Email context and experimental labels"]
MISSING = (None, "", "NULL", "null", "NaN")
INTEGER_FIELDS = ("phishing", "counterpart", "counterpart_email_id")


def parse(key, raw):
    if raw in MISSING:
        return None
    if key in INTEGER_FIELDS:
        try:
            return int(raw)
        except (ValueError, TypeError):
            return raw
    return raw


def compute(rows):
    return [{key: parse(key, row.get(key)) for key in FIELDS} for row in rows]


if __name__ == "__main__":
    from email_features.family_cli import run

    run("context", compute)
