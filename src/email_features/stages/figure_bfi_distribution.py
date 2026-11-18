"""Stage `figure_bfi_distribution`: box plots of the five BFI scores as a vector PDF."""

import argparse

from email_features.figure_style import boxplot_panel

COLUMNS = [
    "bfi_extraversion",
    "bfi_agreeableness",
    "bfi_conscientiousness",
    "bfi_negative_emotionality",
    "bfi_open_mindedness",
]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV")
    parser.add_argument("output", help="Output PDF")
    args = parser.parse_args(argv)
    boxplot_panel(
        args.users,
        args.output,
        COLUMNS,
        y_limits=(1, 5),
        y_label="BFI score (1–5)",
    )


if __name__ == "__main__":
    main()
