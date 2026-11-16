"""Four message-level emotion cues and a contextual sentiment label."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Emotional cues and overall tone"]


def compute(labels):
    """Pick this family's fields from the shared annotation records (one per email)."""
    return [{name: record[name] for name in FIELDS} for record in labels]


if __name__ == "__main__":
    from email_features.family_cli import run

    run("emotions", compute)
