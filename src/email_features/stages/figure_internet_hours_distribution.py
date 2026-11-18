"""Stage `figure_internet_hours_distribution`: daily internet hours as a vector PDF.

One bar per hour value from 1 to 24; the dashed line marks the median.
"""

import argparse

import numpy as np
import pandas as pd

from email_features.figure_style import BLUE, DARK_BLUE, new_panel, save_panel

HOURS = np.arange(1, 25)
X_TICKS = [1, 4, 8, 12, 16, 20, 24]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV (needs `num_hours_day_internet`)")
    parser.add_argument("output", help="Output PDF")
    args = parser.parse_args(argv)

    hours = pd.read_csv(args.users)["num_hours_day_internet"].dropna()
    counts = hours.value_counts().reindex(HOURS, fill_value=0)

    fig, ax = new_panel()
    ax.bar(HOURS, counts, color=BLUE, edgecolor=DARK_BLUE, linewidth=0.6, width=0.8)

    median = hours.median()
    ax.axvline(median, color="black", linestyle="--", linewidth=1)
    ax.text(0.98, 0.95, f"Median = {median:g}", transform=ax.transAxes, ha="right", va="top")

    ax.set_xticks(X_TICKS)
    ax.set_xlabel("Hours of internet use per day")
    ax.set_ylabel("Number of participants")
    save_panel(fig, ax, args.output)


if __name__ == "__main__":
    main()
