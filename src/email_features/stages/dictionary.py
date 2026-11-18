"""Stage `dictionary`: render the feature dictionary from the ordered, source-neutral feature catalog."""

import argparse
from collections import Counter
from pathlib import Path

from email_features.feature_spec import ENTRIES, FAMILIES
from email_features.paths import DOCS

METHODS = {
    "study_metadata": "Study metadata / experimentally assigned ground truth",
    "deterministic": "Deterministic extraction from displayed message fields and HTML",
    "human_in_the_loop": "LLM-assisted Human-in-the-Loop annotation",
}


def clean(value):
    """One table cell: whitespace collapsed, pipes escaped."""
    return " ".join(str(value).split()).replace("|", r"\|")


def render():
    counts = Counter(entry["acquisition_method"] for entry in ENTRIES)
    lines = [
        "# Email Feature Dictionary",
        "",
        (
            "One row in the dataset represents one HTML email stimulus. The fields below are listed in exactly "
            "the same order as the dataset columns and feature modules."
        ),
        "",
        (
            "**Missing values:** a blank cell means unavailable, undefined or not recorded; it is not equivalent "
            "to zero. Cues refer to text in the email, not to observed participant emotions or verified sender "
            "authenticity."
        ),
        "",
        "## Acquisition methods",
        "",
        (
            f"- **{counts['deterministic']} deterministic features** are computed by fixed Python "
            "rules on visible content and local HTML."
        ),
        (
            f"- **{counts['human_in_the_loop']} judgment-dependent features** are assigned using a "
            "unified LLM-assisted Human-in-the-Loop (HITL) protocol: three complementary readings "
            "from a single model provide candidate labels, two human assessors review independently, "
            "and disagreements are resolved through consensus. These belong to the same "
            "methodological class irrespective of their feature family."
        ),
        (
            f"- **{counts['study_metadata']} study metadata fields** describe experiment-defined "
            "identifiers, authenticity labels, sender information and stimulus pairing."
        ),
        "",
        (
            "**Validation of the distributed artifact.** The included feature matrix is a "
            "reproducible baseline. Completing the independent human review and exporting the "
            "fully adjudicated feature matrix are separate release operations. Consult "
            "`reports/RELEASE_STATUS.json` for the current state; an acquisition-method label in "
            "this dictionary does not certify that the distributed values have already passed the "
            "full HITL review."
        ),
        "",
    ]
    for family in FAMILIES:
        lines += [
            "## " + family,
            "",
            "| Field | Definition | Value / interpretation | Acquisition method |",
            "|---|---|---|---|",
        ]
        for entry in ENTRIES:
            if entry["family"] == family:
                lines.append(
                    f"| `{entry['name']}` | {clean(entry['definition'])} | {clean(entry['values'])} "
                    f"| {METHODS[entry['acquisition_method']]} |"
                )
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_md", nargs="?", default=str(DOCS / "FEATURE_DICTIONARY.md"))
    args = parser.parse_args(argv)
    Path(args.output_md).write_text(render(), encoding="utf-8")


if __name__ == "__main__":
    main()
