"""Stage `figure_stp_distribution`: box plots of the ten STP scores as a vector PDF."""

import argparse

from email_features.figure_style import boxplot_panel

COLUMNS = [
    "stp_lack_of_premeditation",
    "stp_need_for_consistency",
    "stp_sensation_seeking",
    "stp_lack_of_self_control",
    "stp_social_influence",
    "stp_need_for_avoidance_of_similarity",
    "stp_risk_preferences",
    "stp_positive_attitudes_towards_advertising",
    "stp_need_for_cognition",
    "stp_need_for_uniqueness",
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
        y_label="STP score (1–7)",
        wide=True,
    )


if __name__ == "__main__":
    main()
