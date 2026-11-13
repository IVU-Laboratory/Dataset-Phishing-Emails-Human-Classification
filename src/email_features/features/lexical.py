"""Counts of English thematic phrases; lexical occurrence is not semantic validation."""

import json

from email_features.core import all_text, count_phrases
from email_features.feature_spec import FAMILIES
from email_features.paths import RESOURCES

LEXICONS = json.loads((RESOURCES / "lexicons.json").read_text("utf-8"))["LEXICONS"]
FIELDS = FAMILIES["Thematic lexical signals"]


def compute(rows, cfg):
    return [
        {name: count_phrases(all_text(row), LEXICONS[name[4:-6]]) for name in FIELDS}
        for row in rows
    ]


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.lexical")
