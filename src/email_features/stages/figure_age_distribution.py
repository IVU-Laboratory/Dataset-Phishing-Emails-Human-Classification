"""Stage `figure_age_distribution`: histogram of participant ages as a vector PDF.

The dashed line marks the median. The figure has no title: the caption is set in the paper.
"""

import argparse

import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

from email_features.figure_style import BLUE, DARK_BLUE, new_panel, save_panel


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV (needs an `age` column)")
    parser.add_argument("output", help="Output PDF")
    parser.add_argument("--bin-width", type=int, required=True, help="Histogram bin width, years")
    args = parser.parse_args(argv)

    ages = pd.read_csv(args.users)["age"].dropna()
    bin_edges = np.arange(ages.min(), ages.max() + args.bin_width + 1, args.bin_width)

    fig, ax = new_panel()
    ax.hist(ages, bins=bin_edges, color=BLUE, edgecolor=DARK_BLUE, linewidth=0.6)

    # Density estimate scaled from "per year" to "per bin", so it shares the count axis.
    grid = np.linspace(ages.min(), ages.max(), 300)
    density = gaussian_kde(ages)(grid)
    ax.plot(grid, density * len(ages) * args.bin_width, color=DARK_BLUE, linewidth=1.2)

    median = ages.median()
    ax.axvline(median, color="black", linestyle="--", linewidth=1)
    ax.text(median + 1, ax.get_ylim()[1] * 0.95, f"Median = {median:g}", va="top")

    ax.set_xlabel("Age (years)")
    ax.set_ylabel("Number of participants")
    save_panel(fig, ax, args.output)


if __name__ == "__main__":
    main()
