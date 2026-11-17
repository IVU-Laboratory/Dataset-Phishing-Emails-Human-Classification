"""Stage `figure_age_distribution`: histogram of participant ages as a vector PDF.

Bars use the accent blue of the Scientific Data article template (#3498c3). The figure has no
title: the caption is set in the paper.
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

BAR_COLOR = "#3498c3"
EDGE_COLOR = "#1d5a78"
TEXT_COLOR = "#222222"
FIGURE_SIZE_INCHES = (5.0, 3.2)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV (needs an `age` column)")
    parser.add_argument("output", help="Output PDF")
    parser.add_argument("--bin-width", type=int, required=True, help="Histogram bin width, years")
    args = parser.parse_args(argv)

    ages = pd.read_csv(args.users)["age"].dropna()
    bin_edges = np.arange(ages.min(), ages.max() + args.bin_width + 1, args.bin_width)

    plt.rcParams.update(
        {
            "pdf.fonttype": 42,  # embed TrueType glyphs, so the text stays text
            "font.size": 9,
            "text.color": TEXT_COLOR,
            "axes.labelcolor": TEXT_COLOR,
            "xtick.color": TEXT_COLOR,
            "ytick.color": TEXT_COLOR,
        }
    )
    fig, ax = plt.subplots(figsize=FIGURE_SIZE_INCHES)
    ax.hist(ages, bins=bin_edges, color=BAR_COLOR, edgecolor=EDGE_COLOR, linewidth=0.6)

    # Density estimate scaled from "per year" to "per bin", so it shares the count axis.
    grid = np.linspace(ages.min(), ages.max(), 300)
    density = gaussian_kde(ages)(grid)
    ax.plot(grid, density * len(ages) * args.bin_width, color=EDGE_COLOR, linewidth=1.4)

    ax.set_xlabel("Age (years)")
    ax.set_ylabel("Number of participants")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(args.output, metadata={"CreationDate": None, "Creator": None})


if __name__ == "__main__":
    main()
