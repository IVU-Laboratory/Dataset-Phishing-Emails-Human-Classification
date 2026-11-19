"""Project paths and the file formats shared by the scripts: JSON, CSV tables and hashes.

CSV cells are always read as verbatim strings (no type guessing, no NA conversion) and written as
comma-delimited UTF-8 with a byte-order mark, so a table survives a round trip unchanged.
"""

import hashlib
import json
import math
from pathlib import Path

import pandas as pd

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parents[1]
RESOURCES = PACKAGE_DIR / "resources"
DATA_EXTERNAL = PROJECT_ROOT / "data" / "external"
DATA_DIST = PROJECT_ROOT / "data" / "dist"

ENCODING = "utf-8-sig"
LINE_TERMINATOR = "\r\n"


def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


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


def write_plain_table(path, table):
    """Write a DataFrame of strings as plain UTF-8 CSV: LF line endings and no byte-order mark."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def finite_rounded(value, precision):
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite value: {value}")
        return round(value, precision)
    return value


def write_feature_csv(path, records, columns, precision):
    """Write feature records (dicts) as CSV: floats rounded to `precision`, None written as a blank cell."""
    if len(columns) != len(set(columns)):
        raise ValueError("Duplicate output headers")
    cleaned = [
        {key: finite_rounded(value, precision) for key, value in record.items()}
        for record in records
    ]
    # dtype=object keeps ints as ints and None as None; pandas would turn them into floats and NaN.
    write_table(path, pd.DataFrame(cleaned, columns=columns, dtype=object))
