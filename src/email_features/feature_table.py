"""The published feature table: floats rounded, missing values left blank."""

import math

import pandas as pd

from email_features.config import FLOAT_PRECISION
from email_features.tables import write_table


def finite_rounded(value, precision):
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite value: {value}")
        return round(value, precision)
    return value


def write_feature_csv(path, records, columns, precision=FLOAT_PRECISION):
    """Write feature records (dicts) as CSV: floats rounded to `precision`, None written as a blank cell."""
    if len(columns) != len(set(columns)):
        raise ValueError("Duplicate output headers")
    cleaned = [
        {key: finite_rounded(value, precision) for key, value in record.items()}
        for record in records
    ]
    # dtype=object keeps ints as ints and None as None; pandas would turn them into floats and NaN.
    write_table(path, pd.DataFrame(cleaned, columns=columns, dtype=object))
