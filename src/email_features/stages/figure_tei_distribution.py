"""Stage `figure_tei_distribution`: box plots of the five TEI scores as a vector PDF."""

import argparse

from email_features.figure_style import boxplot_panel

COLUMNS = [
    "tei_total_tei",
    "tei_well_being",
    "tei_self_control",
    "tei_emotionality",
    "tei_sociability",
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
        y_limits=(1, 7),
        y_label="TEI score (1–7)",
    )


if __name__ == "__main__":
    main()
