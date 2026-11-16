"""Stage `dictionary`: render the feature dictionary from the ordered, source-neutral feature catalog."""

import argparse
from pathlib import Path

from email_features.feature_spec import ENTRIES, FAMILIES
from email_features.paths import DOCS


def clean(value):
    """One table cell: whitespace collapsed, pipes escaped."""
    return " ".join(str(value).split()).replace("|", r"\|")


def render():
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
    ]
    for family in FAMILIES:
        lines += [
            "## " + family,
            "",
            "| Field | Definition | Value / interpretation |",
            "|---|---|---|",
        ]
        for entry in ENTRIES:
            if entry["family"] == family:
                lines.append(
                    f"| `{entry['name']}` | {clean(entry['definition'])} | {clean(entry['values'])} |"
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
