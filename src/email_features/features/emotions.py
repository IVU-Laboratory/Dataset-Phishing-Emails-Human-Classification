"""Four message-level emotion cues and a contextual sentiment label."""

from email_features.feature_spec import FAMILIES
from email_features.semantic_runtime import labels

FIELDS = FAMILIES["Emotional cues and overall tone"]


def compute(rows, cfg):
    return [{name: record[name] for name in FIELDS} for record in labels(rows, cfg)]


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.emotions")
