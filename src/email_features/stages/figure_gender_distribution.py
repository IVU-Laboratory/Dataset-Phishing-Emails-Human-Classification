"""Stage `figure_gender_distribution`: bar chart of participant counts by gender as a vector PDF."""

import argparse
import textwrap

import pandas as pd

from email_features.figure_style import BLUE, DARK_BLUE, new_panel, save_panel

GENDER_ORDER = ["Male", "Female", "Others", "Prefer not to say"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV (needs a `gender` column)")
    parser.add_argument("output", help="Output PDF")
    args = parser.parse_args(argv)

    genders = pd.read_csv(args.users)["gender"]
    counts = genders.value_counts().reindex(GENDER_ORDER, fill_value=0)

    fig, ax = new_panel()
    bars = ax.bar(
        [textwrap.fill(name, 10) for name in counts.index],
        counts,
        color=BLUE,
        edgecolor=DARK_BLUE,
        linewidth=0.6,
        width=0.6,
    )
    ax.bar_label(bars, labels=[f"{count}" for count in counts], padding=2)
    ax.set_ylim(0, counts.max() * 1.15)
    ax.set_ylabel("Number of participants")
    ax.text(0.98, 0.95, f"n = {len(genders)}", transform=ax.transAxes, ha="right", va="top")
    save_panel(fig, ax, args.output)


if __name__ == "__main__":
    main()
