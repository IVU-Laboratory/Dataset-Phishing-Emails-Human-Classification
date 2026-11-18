"""Stage `figure_accuracy_distribution`: box plots of participants' accuracy as a vector PDF."""

import argparse

from email_features.figure_style import boxplot_panel

COLUMNS = ["total_accuracy", "phishing_accuracy", "genuine_accuracy"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV")
    parser.add_argument("output", help="Output PDF")
    args = parser.parse_args(argv)
    boxplot_panel(args.users, args.output, COLUMNS, y_limits=(0, 1), y_label="Accuracy")


if __name__ == "__main__":
    main()
