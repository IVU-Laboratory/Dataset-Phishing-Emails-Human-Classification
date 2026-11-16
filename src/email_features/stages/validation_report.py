"""Stage `validation_report`: render the Markdown validation report from the validation statistics."""

import argparse
import json
from pathlib import Path

from email_features.paths import REPORTS


def render_markdown(stats):
    class_counts = stats["class_counts"]
    constant = stats["constant_fields"]
    duplicates = stats["identical_value_pattern_groups"]
    lines = [
        "# Technical validation report",
        "",
        "This document reports only checks supported by the distributed files and code.",
        "",
        (
            f"- **Stimuli:** {stats['row_count']} HTML emails ({class_counts.get('0', 0)} genuine; "
            f"{class_counts.get('1', 0)} phishing)."
        ),
        (
            f"- **Feature matrix:** {stats['row_count']} rows, {stats['field_count']} columns "
            "(comma-delimited UTF-8 CSV)."
        ),
        f"- **Email identifiers:** unique; {stats['reciprocal_pairs']} reciprocal counterpart pairs.",
        "- **Schema:** CSV headers match the machine-readable feature catalog exactly.",
        f"- **Constant columns in this sample:** {len(constant)}: "
        + (", ".join("`" + name + "`" for name in constant) or "none")
        + ".",
        (
            f"- **Identical value-pattern groups in this sample:** {len(duplicates)}. "
            "This is not evidence of conceptual equivalence."
        ),
        (
            f"- **Recorded contextual judgments:** {stats['recorded_semantic_votes']} individual votes; "
            f"{stats['recorded_semantic_unanimous_categories']} unanimous final categories, "
            f"{stats['recorded_semantic_2_of_3_categories']} two-of-three, "
            f"{stats['recorded_semantic_no_majority_categories']} without a majority."
        ),
        (
            "- **Independence caveat:** all three recorded annotation readings came from the same assistant. "
            "No inter-human agreement statistics can be supported by these records."
        ),
        (
            "- **Human review status:** ratings from two independent human coders and the reconciled labels have not "
            "been supplied in this release; no human-validated label set is claimed."
        ),
        "- **Behavioral response data:** not included; email `id` provides the future relationship key.",
        "",
        "## Missing observations",
        "",
        "Blank values indicate missing, inapplicable or undefined information, not zero.",
        "",
        "| Column | Missing cells |",
        "|---|---:|",
    ]
    for field, count in sorted(stats["fields_with_missing_values"].items()):
        lines.append(f"| `{field}` | {count} |")
    lines += [
        "",
        "## Reproduction and scope",
        "",
        "Run `python -m unittest discover -s tests -v`, then execute the command in the top-level README.",
        (
            "No network requests to email links are made. The code cannot infer MIME, DNS, certificate, WHOIS "
            "or live website properties from these HTML stimuli."
        ),
        "The optional OpenAI API path has an interface-level mocked test, but no live API execution is claimed.",
        (
            "Original supplied message-cue annotations are preserved; independent verification of their coding "
            "protocol is not represented by software tests."
        ),
        "",
        "## Sample-dependent equal-value groups",
        "",
    ]
    for group in duplicates:
        lines.append("- " + ", ".join(f"`{name}`" for name in group))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stats_json", nargs="?", default=str(REPORTS / "TECHNICAL_VALIDATION.json")
    )
    parser.add_argument("output_md", nargs="?", default=str(REPORTS / "TECHNICAL_VALIDATION.md"))
    args = parser.parse_args(argv)
    stats = json.loads(Path(args.stats_json).read_text(encoding="utf-8"))
    Path(args.output_md).write_text(render_markdown(stats), encoding="utf-8")


if __name__ == "__main__":
    main()
