"""Compute the questionnaire scores from the item-level responses of the participant table.

The scoring follows Table 2 of the paper. For each questionnaire the reversed items are inverted
on the scale of the instrument (new = maximum + 1 - answer) and each score is the mean of its
items. The raw item columns (`bfi_q*`, `stp_q*`, `tei_q*`) are removed; the scores are inserted
after `num_hours_day_internet`.
"""

import argparse

import pandas as pd

from email_features.files import read_table, write_plain_table

DECIMALS = 7
LAST_PROFILE_COLUMN = "num_hours_day_internet"


def item_columns(prefix, count):
    return [f"{prefix}_q{number}" for number in range(1, count + 1)]


def read_items(users, prefix, count, maximum):
    """The items of a questionnaire as integers indexed by item number; checks the scale range."""
    columns = item_columns(prefix, count)
    missing = [column for column in columns if column not in users.columns]
    if missing:
        raise ValueError(f"Missing {prefix} item columns: {missing}")
    items = users[columns].apply(pd.to_numeric, errors="raise")
    if items.isna().any().any() or (items % 1 != 0).any().any():
        raise ValueError(f"{prefix} items must be whole numbers with no missing value")
    if ((items < 1) | (items > maximum)).any().any():
        raise ValueError(f"{prefix} items must be between 1 and {maximum}")
    return items.astype(int).set_axis(range(1, count + 1), axis=1)


def average(items, scales):
    """One column per scale: the mean of the listed item numbers."""
    return pd.DataFrame(
        {name: items[numbers].mean(axis=1) for name, numbers in scales.items()},
        index=items.index,
    )


def score_stp(users):
    """StP-II-B: 30 items, scale 1-7, ten dimensions of three consecutive items."""
    maximum = 7
    reversed_items = [16, 17, 18]
    scales = {
        "stp_lack_of_premeditation": [1, 2, 3],
        "stp_need_for_consistency": [4, 5, 6],
        "stp_sensation_seeking": [7, 8, 9],
        "stp_lack_of_self_control": [10, 11, 12],
        "stp_social_influence": [13, 14, 15],
        "stp_need_for_avoidance_of_similarity": [16, 17, 18],
        "stp_risk_preferences": [19, 20, 21],
        "stp_positive_attitudes_towards_advertising": [22, 23, 24],
        "stp_need_for_cognition": [25, 26, 27],
        "stp_need_for_uniqueness": [28, 29, 30],
    }
    items = read_items(users, "stp", 30, maximum)
    items[reversed_items] = maximum + 1 - items[reversed_items]
    return average(items, scales)


def score_bfi(users):
    """BFI-2-XS: 15 items, scale 1-5, five dimensions of three items."""
    maximum = 5
    reversed_items = [1, 3, 7, 8, 10, 14]
    scales = {
        "bfi_extraversion": [1, 6, 11],
        "bfi_agreeableness": [2, 7, 12],
        "bfi_conscientiousness": [3, 8, 13],
        "bfi_negative_emotionality": [4, 9, 14],
        "bfi_open_mindedness": [5, 10, 15],
    }
    items = read_items(users, "bfi", 15, maximum)
    items[reversed_items] = maximum + 1 - items[reversed_items]
    return average(items, scales)


def score_tei(users):
    """TEIQue-SF: 30 items, scale 1-7, four factors and the global score over all items."""
    maximum = 7
    reversed_items = [2, 4, 5, 7, 8, 10, 12, 13, 14, 16, 18, 22, 25, 26, 28]
    scales = {
        "tei_total_tei": list(range(1, 31)),
        "tei_well_being": [5, 20, 9, 24, 12, 27],
        "tei_self_control": [4, 19, 7, 22, 15, 30],
        "tei_emotionality": [1, 16, 2, 17, 8, 23, 13, 28],
        "tei_sociability": [6, 21, 10, 25, 11, 26],
    }
    items = read_items(users, "tei", 30, maximum)
    items[reversed_items] = maximum + 1 - items[reversed_items]
    return average(items, scales)


def score_questionnaires(users):
    """The participant table with the scores instead of the raw items, as text."""
    scores = pd.concat([score_stp(users), score_bfi(users), score_tei(users)], axis=1)
    # str() of a rounded float keeps the published text, such as 3.0 and 3.6666667
    scores = scores.map(lambda value: str(round(float(value), DECIMALS)))
    profile = users.drop(columns=users.filter(regex=r"^(bfi|stp|tei)_q\d+$").columns)
    position = profile.columns.get_loc(LAST_PROFILE_COLUMN) + 1
    return pd.concat([profile.iloc[:, :position], scores, profile.iloc[:, position:]], axis=1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("users_csv", help="Participant table written by clean_participants")
    parser.add_argument("output_csv", help="Participant table with the scores instead of the items")
    args = parser.parse_args(argv)
    write_plain_table(args.output_csv, score_questionnaires(read_table(args.users_csv)))


if __name__ == "__main__":
    main()
