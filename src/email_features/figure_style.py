"""Shared look of the paper's figure panels: sizes, colors, font and box plots."""

import textwrap

import matplotlib.pyplot as plt
import pandas as pd

BLUE = "#3498c3"  # accent blue of the Scientific Data article template
DARK_BLUE = "#1d5a78"
ORANGE = "#f7af72"
GREY = "#a6a6a6"
TEXT_COLOR = "#222222"
FONT_SIZE = 8
PANEL_SIZE_INCHES = (5.0, 2.5)  # 2:1
WIDE_PANEL_SIZE_INCHES = (10.0, 2.5)  # 4:1
LABEL_WRAP_CHARS = 14
Y_PADDING = 0.04
SCALE_PREFIXES = {"stp", "bfi", "tei"}


def new_panel(wide=False):
    plt.rcParams.update(
        {
            "pdf.fonttype": 42,  # embed TrueType glyphs, so the text stays text
            "font.size": FONT_SIZE,
            "text.color": TEXT_COLOR,
            "axes.labelcolor": TEXT_COLOR,
            "xtick.color": TEXT_COLOR,
            "ytick.color": TEXT_COLOR,
        }
    )
    size = WIDE_PANEL_SIZE_INCHES if wide else PANEL_SIZE_INCHES
    return plt.subplots(figsize=size)


def save_panel(fig, ax, output):
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(output, metadata={"CreationDate": None, "Creator": None})


def readable(column):
    """`stp_need_for_cognition` -> `Need for cognition`, `tei_total_tei` -> `Total TEI`."""
    words = column.split("_")
    if words[0] in SCALE_PREFIXES:
        words = words[1:]
    if words[-1] == "accuracy":
        words = words[:-1]
    text = " ".join(words).capitalize().replace("tei", "TEI")
    return "\n".join(textwrap.wrap(text, LABEL_WRAP_CHARS, break_long_words=False))


def boxplot_panel(users_csv, output, columns, y_limits, y_label, colors=None, wide=False):
    """One box per column of the users table, in the order given."""
    users = pd.read_csv(users_csv)
    fig, ax = new_panel(wide)
    boxes = ax.boxplot(
        [users[column] for column in columns],
        tick_labels=[readable(column) for column in columns],
        patch_artist=True,
        widths=0.55,
        medianprops={"color": TEXT_COLOR, "linewidth": 1.2},
        whiskerprops={"color": DARK_BLUE, "linewidth": 0.8},
        capprops={"color": DARK_BLUE, "linewidth": 0.8},
        flierprops={
            "marker": "o",
            "markersize": 2.5,
            "markerfacecolor": GREY,
            "markeredgewidth": 0,
        },
    )
    for box, color in zip(boxes["boxes"], colors or [BLUE] * len(columns)):
        box.set(facecolor=color, edgecolor=DARK_BLUE, linewidth=0.8)
    low, high = y_limits
    padding = Y_PADDING * (high - low)  # keeps whiskers at the scale limits off the frame
    ax.set_ylim(low - padding, high + padding)
    ax.set_ylabel(y_label)
    save_panel(fig, ax, output)
