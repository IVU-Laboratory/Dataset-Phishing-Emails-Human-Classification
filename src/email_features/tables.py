"""Reading and writing the project's CSV tables with pandas.

Cells are always read as verbatim strings (no type guessing, no NA conversion) and written as
comma-delimited UTF-8 with a byte-order mark, so a table survives a round trip unchanged.
"""

from pathlib import Path

import pandas as pd

ENCODING = "utf-8-sig"
LINE_TERMINATOR = "\r\n"


def read_table(path):
    """Read a CSV as a DataFrame of strings; reject duplicate headers and ragged records."""
    # header=None keeps duplicated header names (pandas would rename them) and
    # turns records that are too short into NaN, which is rejected below.
    raw = pd.read_csv(path, header=None, dtype=str, keep_default_na=False, encoding=ENCODING)
    columns = raw.iloc[0].tolist()
    if len(set(columns)) != len(columns):
        raise ValueError(f"Duplicated CSV headers in {path}")
    table = raw.iloc[1:].set_axis(columns, axis=1).reset_index(drop=True)
    if table.isna().any().any():
        raise ValueError(f"Malformed CSV record in {path}")
    return table


def read_rows(path):
    """Study CSV as a list of {column: string} records; it must have records and a `content` column."""
    table = read_table(path)
    if table.empty:
        raise ValueError("Input CSV contains no records")
    if "content" not in table.columns:
        raise ValueError("Required input field: content")
    return table.to_dict("records")


def write_table(path, table):
    """Write a DataFrame of strings as CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, encoding=ENCODING, lineterminator=LINE_TERMINATOR)
