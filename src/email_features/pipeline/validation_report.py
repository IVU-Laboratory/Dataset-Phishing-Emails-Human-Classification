"""Render the Markdown validation report from the validation statistics."""

import argparse
import json
from pathlib import Path

DIFFICULTY_ORDER = {"easy": 0, "medium": 1, "hard": 2}


def compositions(counts):
    """'label: n participants' for each composition, most frequent first."""
    return "; ".join(f"{label}: {n}" for label, n in sorted(counts.items(), key=lambda i: -i[1]))


def balance(counts):
    """'name: phishing/legitimate' for each value of a topic or difficulty."""
    return "; ".join(
        f"{name} {n['phishing']}/{n['legitimate']}"
        for name, n in sorted(counts.items(), key=lambda i: DIFFICULTY_ORDER.get(i[0], 0))
    )


def render_markdown(stats):
    class_counts = stats["class_counts"]
    constant = stats["constant_fields"]
    methods = stats["acquisition_method_counts"]
    per_email = stats["evaluations_per_email"]
    lines = [
        "# Technical validation report",
        "",
        (
            "Checks computed by the `validate` stage on the released files. The paper's Technical "
            "Validation section is the reference for their interpretation."
        ),
        "",
        "## Email corpus and features",
        "",
        (
            f"- **Stimuli:** {stats['row_count']} HTML emails ({class_counts.get('0', 0)} legitimate; "
            f"{class_counts.get('1', 0)} phishing), {stats['reciprocal_pairs']} reciprocal counterpart pairs, "
            "unique identifiers."
        ),
        (
            f"- **Columns:** {stats['field_count']}, matching the feature catalog in names and order "
            f"({methods['study_metadata']} study metadata, "
            f"{methods['stimulus_design']} stimulus-design descriptors, "
            f"{methods['deterministic']} deterministic features, "
            f"{methods['direct_coding']} directly coded cues, "
            f"{methods['human_in_the_loop']} LLM-assisted HITL semantic descriptors)."
        ),
        f"- **Emails per topic (phishing/legitimate):** {balance(stats['emails_per_topic'])}.",
        f"- **Emails per intended difficulty (phishing/legitimate):** {balance(stats['emails_per_difficulty'])}.",
        f"- **Blank cells:** {stats['blank_cells']} of {stats['total_cells']:,}.",
        (
            f"- **Constant columns:** {len(constant)}: "
            + (", ".join(f"`{name}`" for name in constant) or "none")
            + "."
        ),
        (
            f"- **LLM readings of the message-text descriptors:** {stats['recorded_semantic_votes']:,} "
            f"judgments, {stats['recorded_semantic_unanimous_categories']} unanimous and "
            f"{stats['recorded_semantic_2_of_3_categories']} two-to-one provisional labels, "
            f"{stats['recorded_semantic_no_majority_categories']} without a majority. All readings come "
            "from one model, so this is consistency across prompts, not inter-rater reliability."
        ),
        "",
        "## Participants and responses",
        "",
        (
            f"- **Participants:** {stats['participants']}, unique identifiers, "
            f"{stats['participants_with_responses']} with responses; "
            f"{'all values within the expected ranges' if not stats['participant_values_out_of_range'] else 'values out of range: ' + ', '.join(stats['participant_values_out_of_range'])}."
        ),
        (
            "- **Psychometric scores:** compared with the source participant table, "
            f"{stats['participants_with_changed_psychometric_scores']} participants differ."
        ),
        (
            "- **Performance measures:** recomputed from the responses, "
            f"{stats['participants_with_unmatched_performance']} participants differ from the released values."
        ),
        (
            f"- **Responses:** {stats['responses']:,}; confidence from "
            f"{stats['confidence_range'][0]} to {stats['confidence_range'][1]}."
        ),
        f"- **Topics:** all six appear in the set of {stats['participants_with_all_topics']} participants.",
        f"- **Class composition per participant:** {compositions(stats['class_composition'])}.",
        f"- **Difficulty composition per participant:** {compositions(stats['difficulty_composition'])}.",
        (
            f"- **Evaluations per email:** {per_email['min']} to {per_email['max']} "
            f"(median {per_email['median']:g})."
        ),
        (
            f"- **Repeated participant--email records:** {stats['repeated_pairs']} pairs, "
            f"{stats['repeated_extra_rows']} additional rows; "
            f"{'identical classification and confidence within each pair' if stats['repeats_with_identical_answers'] else 'answers differ within some pairs'}."
        ),
        (
            f"- **Overall accuracy:** {stats['accuracy_all_records']:.1%} on all records, "
            f"{stats['accuracy_without_repeats']:.1%} without the repeats."
        ),
        "",
        "### Accuracy by class and intended difficulty",
        "",
        "| Class | Intended difficulty | Emails | Evaluations | Accuracy (%) |",
        "|---|---|---:|---:|---:|",
    ]
    rows = sorted(
        stats["accuracy_by_class_and_difficulty"],
        key=lambda row: (row["class"] != "phishing", DIFFICULTY_ORDER[row["difficulty"]]),
    )
    for row in rows:
        lines.append(
            f"| {row['class'].capitalize()} | {row['difficulty'].capitalize()} | {row['emails']} "
            f"| {row['evaluations']:,} | {100 * row['accuracy']:.1f} |"
        )
    lines += [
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
        "## Scope",
        "",
        (
            "No network requests to email links are made. The code cannot infer MIME, DNS, certificate, "
            "WHOIS or live website properties from these HTML stimuli."
        ),
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stats_json", help="Statistics written by validate")
    parser.add_argument("output_md", help="Markdown report")
    args = parser.parse_args(argv)
    stats = json.loads(Path(args.stats_json).read_text(encoding="utf-8"))
    Path(args.output_md).write_text(render_markdown(stats), encoding="utf-8")


if __name__ == "__main__":
    main()
