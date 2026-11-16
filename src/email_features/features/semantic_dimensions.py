"""Twelve ordinal (0..4) contextual content dimensions for each email."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Contextual semantic dimensions"]


def compute(labels):
    """Pick this family's fields from the shared annotation records (one per email)."""
    return [{name: record[name] for name in FIELDS} for record in labels]


if __name__ == "__main__":
    from email_features.family_cli import run

    run("semantic_dimensions", compute)
