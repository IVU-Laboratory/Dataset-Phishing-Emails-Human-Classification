"""Read provided content-cue labels without inferring or modifying their meaning."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Annotated message cues"]
MISSING = (None, "", "NULL", "null", "NaN")


def parse(raw):
    if raw in MISSING:
        return None
    try:
        number = float(raw)
    except (ValueError, TypeError):
        return raw
    return int(number) if number.is_integer() else number


def compute(rows):
    return [{key: parse(row.get(key)) for key in FIELDS} for row in rows]


if __name__ == "__main__":
    from email_features.family_cli import run

    run("annotated_cues", compute)
