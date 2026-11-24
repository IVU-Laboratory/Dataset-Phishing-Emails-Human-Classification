"""Write the blank form for the human review of the 23 semantic descriptors.

This is where the automated pipeline waits for people. Every email-descriptor slot lists the
proposal of the model readings (majority of the three) and leaves `reviewer_a`, `reviewer_b` and
`consensus` empty. The reviewers fill a copy of this file and save it as the ratings file that
`finalize_semantic_review` reads; until then the pipeline stops there.
"""

import argparse

import pandas as pd

from email_features.files import read_json, write_table
from email_features.semantic import LABEL_NAMES

COLUMNS = (
    "email_id",
    "feature",
    "existing_value",
    "llm_proposal",
    "reviewer_a",
    "reviewer_b",
    "consensus",
)
HUMAN_COLUMNS = ("reviewer_a", "reviewer_b", "consensus")


def review_template(labels):
    """The review form as a DataFrame of strings: one slot per email and descriptor.

    `labels` is the `labels` list of the semantic labels JSON. A missing proposal is left blank.
    """
    slots = [
        {
            "email_id": record["id"],
            "feature": name,
            "existing_value": ""
            if record["values"][name] is None
            else str(record["values"][name]),
        }
        for record in labels
        for name in LABEL_NAMES
    ]
    template = pd.DataFrame(slots, dtype=str)
    template["llm_proposal"] = template["existing_value"]
    template[list(HUMAN_COLUMNS)] = ""
    return template[list(COLUMNS)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("semantic_labels_json", help="Interim JSON written by annotate_semantic")
    parser.add_argument("output_csv", help="Blank review form for the reviewers")
    args = parser.parse_args(argv)
    template = review_template(read_json(args.semantic_labels_json)["labels"])
    write_table(args.output_csv, template)


if __name__ == "__main__":
    main()
