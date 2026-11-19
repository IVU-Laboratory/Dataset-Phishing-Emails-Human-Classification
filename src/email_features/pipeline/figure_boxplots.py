"""Box plots of the participant scores of one instrument as a vector PDF.

One box per column of the users table, in the order given. The columns, the scale limits and the
panel width of each figure are the `figure_boxplots` section of params.yaml.
"""

import argparse

from email_features.figures import boxplot_panel


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users", help="Released users CSV")
    parser.add_argument("output", help="Output PDF")
    parser.add_argument(
        "--columns", required=True, help="Comma-separated columns of the users CSV"
    )
    parser.add_argument("--y-min", type=float, required=True, help="Lower limit of the scale")
    parser.add_argument("--y-max", type=float, required=True, help="Upper limit of the scale")
    parser.add_argument("--y-label", required=True)
    parser.add_argument("--panel", choices=["standard", "wide"], required=True)
    args = parser.parse_args(argv)
    boxplot_panel(
        args.users,
        args.output,
        args.columns.split(","),
        y_limits=(args.y_min, args.y_max),
        y_label=args.y_label,
        wide=args.panel == "wide",
    )


if __name__ == "__main__":
    main()
