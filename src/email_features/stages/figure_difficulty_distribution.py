"""Stage `figure_difficulty_distribution`: two-level donut chart of the email corpus as a vector PDF.

The inner ring splits the emails into legitimate and phishing. The outer ring splits each of them
by difficulty level. Every difficulty segment is labelled with its share within its own class and
its share of the whole corpus.
"""

import argparse

import matplotlib.pyplot as plt
import pandas as pd

CLASS_ORDER = [(0, "Legitimate"), (1, "Phishing")]
DIFFICULTY_ORDER = ["easy", "medium", "hard"]
CLASS_COLORS = {0: "#3498c3", 1: "#f7af72"}  # accent colours of the Scientific Data template
TEXT_COLOR = "#222222"
FIGURE_SIZE_INCHES = (5.0, 4.2)
RING_WIDTH = 0.42
INNER_RADIUS = 0.25
OUTER_RADIUS = INNER_RADIUS + 2 * RING_WIDTH


def shade(color, difficulty):
    """Lighter for easy, the class color for medium, darker for hard."""
    red, green, blue = (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    if difficulty == "easy":
        mixed = [channel + (1 - channel) * 0.5 for channel in (red, green, blue)]
    elif difficulty == "hard":
        mixed = [channel * 0.7 for channel in (red, green, blue)]
    else:
        mixed = [red, green, blue]
    return tuple(mixed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails", help="Released emails CSV (`phishing`, `difficulty_level`)")
    parser.add_argument("output", help="Output PDF")
    args = parser.parse_args(argv)

    emails = pd.read_csv(args.emails)
    total = len(emails)
    counts = emails.groupby(["phishing", "difficulty_level"]).size()

    class_sizes = [int(counts[label].sum()) for label, _ in CLASS_ORDER]
    difficulty_rows = [
        (label, difficulty, int(counts[label][difficulty]))
        for label, _ in CLASS_ORDER
        for difficulty in DIFFICULTY_ORDER
        if difficulty in counts[label].index
    ]

    plt.rcParams.update({"pdf.fonttype": 42, "font.size": 9, "text.color": TEXT_COLOR})
    fig, ax = plt.subplots(figsize=FIGURE_SIZE_INCHES)
    pie_style = {"startangle": 90, "counterclock": False}
    edge = {"width": RING_WIDTH, "edgecolor": "white", "linewidth": 1.5}

    inner_labels = [
        f"{name}\n{100 * size / total:.1f}%\n(n = {size})"
        for (_, name), size in zip(CLASS_ORDER, class_sizes)
    ]
    ax.pie(
        class_sizes,
        radius=INNER_RADIUS + RING_WIDTH,
        colors=[CLASS_COLORS[label] for label, _ in CLASS_ORDER],
        labels=inner_labels,
        labeldistance=(INNER_RADIUS + RING_WIDTH / 2) / (INNER_RADIUS + RING_WIDTH),
        textprops={"ha": "center", "va": "center", "fontweight": "bold", "fontsize": 8},
        wedgeprops=edge,
        **pie_style,
    )

    class_totals = dict(zip((label for label, _ in CLASS_ORDER), class_sizes))
    outer_labels = [
        f"{difficulty.capitalize()}\n{100 * size / class_totals[label]:.1f}% of "
        f"{dict(CLASS_ORDER)[label].lower()}\n{100 * size / total:.1f}% of all"
        for label, difficulty, size in difficulty_rows
    ]
    ax.pie(
        [size for _, _, size in difficulty_rows],
        radius=OUTER_RADIUS,
        colors=[
            shade(CLASS_COLORS[label], difficulty) for label, difficulty, _ in difficulty_rows
        ],
        labels=outer_labels,
        labeldistance=1.17,
        textprops={"ha": "center", "va": "center", "fontsize": 8},
        wedgeprops=edge,
        **pie_style,
    )
    ax.set(aspect="equal")
    fig.tight_layout()
    fig.savefig(args.output, metadata={"CreationDate": None, "Creator": None})


if __name__ == "__main__":
    main()
