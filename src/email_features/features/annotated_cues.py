"""Annotated message cues: the 27 content-cue labels, taken from the coded judgment labels."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Annotated message cues"]


def compute(rows, coded):
    return [{key: values[key] for key in FIELDS} for values in coded]


if __name__ == "__main__":
    from email_features.family_cli import run

    run("annotated_cues", compute)
