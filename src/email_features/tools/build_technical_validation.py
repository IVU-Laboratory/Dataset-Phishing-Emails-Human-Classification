"""Generate an evidence-based, non-inferential QA report from the release files."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

from email_features.core import CSV_DELIMITER
from email_features.paths import DATA_EXTERNAL, DATA_PROCESSED, DATA_RAW, REPORTS


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compute_stats(csvfile, source_csv, source_zip, votes_file):
    csvfile = Path(csvfile)
    source_csv = Path(source_csv)
    with csvfile.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=CSV_DELIMITER)
        fields = reader.fieldnames
        rows = list(reader)
    ids = [r["id"] for r in rows]
    from email_features.feature_spec import COLUMNS, FAMILIES

    if fields != COLUMNS:
        raise ValueError("Feature catalog and CSV are not aligned")
    if len(set(ids)) != len(ids):
        raise ValueError("Missing or duplicate email rows")
    zeros = [x for x in fields if len({r[x] for r in rows}) == 1]
    missing = {f: sum(r[f].strip() in ("", "NULL", "null", "NaN") for r in rows) for f in fields}
    patterns = defaultdict(list)
    for key in fields:
        patterns[tuple(r[key] for r in rows)].append(key)
    duplicates = [names for names in patterns.values() if len(names) > 1]
    rawrows = list(csv.DictReader(source_csv.open(encoding="utf-8-sig"), delimiter=CSV_DELIMITER))
    if [x["id"] for x in rawrows] != ids:
        raise ValueError("Raw IDs differ from published IDs")
    pairs = {r["id"]: r["counterpart_email_id"] for r in rows if r["counterpart"] == "1"}
    for rid, other in pairs.items():
        if pairs.get(other) != rid:
            raise ValueError("Counterpart pair not reciprocal: " + rid)
    votes = json.loads(Path(votes_file).read_text(encoding="utf-8"))
    if len(votes["items"]) != len(rows):
        raise ValueError("Incorrect recorded vote count")
    from email_features.semantic_prompts import FEATURES

    unanimity = 0
    majority = 0
    no_majority = 0
    for v in votes["items"]:
        if len(v["passes"]) != 3:
            raise ValueError("Bad number of reading lenses")
        for f in FEATURES:
            counts = Counter(p[f] for p in v["passes"])
            best = max(counts.values())
            if best == 3:
                unanimity += 1
            elif best == 2:
                majority += 1
            else:
                no_majority += 1
    stats = {
        "release_status": "automatic-annotation release candidate; independent human adjudication NOT yet evidenced",
        "row_count": len(rows),
        "field_count": len(fields),
        "column_groups": {n: len(names) for n, names in FAMILIES.items()},
        "class_counts": dict(Counter(r["phishing"] for r in rows)),
        "email_id_unique": len(set(ids)) == len(ids),
        "reciprocal_paired_stimuli": len(pairs),
        "reciprocal_pairs": len(pairs) // 2,
        "csv_schema_matches_catalog": True,
        "constant_fields": zeros,
        "identical_value_pattern_groups": duplicates,
        "fields_with_missing_values": {n: v for n, v in missing.items() if v > 0},
        "recorded_semantic_lenses": 3,
        "recorded_semantic_categories": len(FEATURES),
        "recorded_semantic_votes": len(rows) * 3 * len(FEATURES),
        "recorded_semantic_unanimous_categories": unanimity,
        "recorded_semantic_2_of_3_categories": majority,
        "recorded_semantic_no_majority_categories": no_majority,
        "annotator_independence": "Three repeated readings by one assistant; not three independent annotators",
        "independent_human_reviewer_labels_supplied": False,
        "human_kappa": "not computable without paired human ratings",
        "participant_responses_supplied": False,
        "participant_join_key": "id on email side; expected email_id or configured equivalent on responses side",
        "published_csv_sha256": sha(csvfile),
        "source_html_archive_sha256": sha(source_zip),
        "source_csv_sha256": sha(source_csv),
    }
    return stats


def render_markdown(stats):
    zeros = stats["constant_fields"]
    duplicates = stats["identical_value_pattern_groups"]
    unanimity = stats["recorded_semantic_unanimous_categories"]
    majority = stats["recorded_semantic_2_of_3_categories"]
    no_majority = stats["recorded_semantic_no_majority_categories"]
    lines = [
        "# Technical validation report",
        "",
        "This document reports only checks supported by the distributed files and code.",
        "",
        f"- **Stimuli:** {stats['row_count']} HTML emails ({stats['class_counts'].get('0', 0)} genuine; {stats['class_counts'].get('1', 0)} phishing).",
        f"- **Feature matrix:** {stats['row_count']} rows, {stats['field_count']} columns (comma-delimited UTF-8 CSV).",
        f"- **Email identifiers:** unique; {stats['reciprocal_pairs']} reciprocal counterpart pairs.",
        "- **Schema:** CSV headers match the machine-readable feature catalog exactly.",
        f"- **Constant columns in this sample:** {len(zeros)}: "
        + (", ".join("`" + a + "`" for a in zeros) or "none")
        + ".",
        f"- **Identical value-pattern groups in this sample:** {len(duplicates)}. This is not evidence of conceptual equivalence.",
        f"- **Recorded contextual judgments:** {stats['recorded_semantic_votes']} individual votes; {unanimity} unanimous final categories, {majority} two-of-three, {no_majority} without a majority.",
        "- **Independence caveat:** all three recorded annotation readings came from the same assistant. No inter-human agreement statistics can be supported by these records.",
        "- **Human review status:** ratings from two independent human coders and the reconciled labels have not been supplied in this release; no human-validated label set is claimed.",
        "- **Behavioral response data:** not included; email `id` provides the future relationship key.",
        "",
        "## Missing observations",
        "",
        "Blank values indicate missing, inapplicable or undefined information, not zero.",
        "",
        "| Column | Missing cells |",
        "|---|---:|",
    ]
    for f, num in sorted(stats["fields_with_missing_values"].items()):
        lines.append(f"| `{f}` | {num} |")
    lines.extend(
        [
            "",
            "## Reproduction and scope",
            "",
            "Run `python -m unittest discover -s tests -v`, then execute the command in the top-level README.",
            "No network requests to email links are made. The code cannot infer MIME, DNS, certificate, WHOIS or live website properties from these HTML stimuli.",
            "The optional OpenAI API path has an interface-level mocked test, but no live API execution is claimed.",
            "Original supplied message-cue annotations are preserved; independent verification of their coding protocol is not represented by software tests.",
            "",
            "## Sample-dependent equal-value groups",
            "",
        ]
    )
    for group in duplicates:
        lines.append("- " + ", ".join(f"`{x}`" for x in group))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser(
        "stats", help="Run the integrity checks and write the validation statistics as JSON"
    )
    s.add_argument("output_json", nargs="?", default=str(REPORTS / "TECHNICAL_VALIDATION.json"))
    s.add_argument("--processed-csv", default=str(DATA_PROCESSED / "EmailFeatures.csv"))
    s.add_argument("--source-csv", default=str(DATA_RAW / "emails.csv"))
    s.add_argument("--source-zip", default=str(DATA_RAW / "emails.zip"))
    s.add_argument("--votes-file", default=str(DATA_EXTERNAL / "semantic_votes.json"))
    r = sub.add_parser("report", help="Render the Markdown report from the statistics JSON")
    r.add_argument("stats_json", nargs="?", default=str(REPORTS / "TECHNICAL_VALIDATION.json"))
    r.add_argument("output_md", nargs="?", default=str(REPORTS / "TECHNICAL_VALIDATION.md"))
    a = p.parse_args(argv)
    if a.command == "stats":
        stats = compute_stats(a.processed_csv, a.source_csv, a.source_zip, a.votes_file)
        Path(a.output_json).write_text(
            json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(
            "QA generated:",
            stats["row_count"],
            stats["field_count"],
            "votes",
            stats["recorded_semantic_votes"],
        )
    else:
        stats = json.loads(Path(a.stats_json).read_text(encoding="utf-8"))
        Path(a.output_md).write_text(render_markdown(stats), encoding="utf-8")


if __name__ == "__main__":
    main()
