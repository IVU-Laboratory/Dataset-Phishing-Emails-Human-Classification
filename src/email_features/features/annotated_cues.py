"""Read provided content-cue labels without inferring or modifying their meaning."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Annotated message cues"]


def compute(rows, cfg):
    result = []
    for row in rows:
        values = {}
        for key in FIELDS:
            raw = row.get(key)
            if raw in (None, "", "NULL", "null", "NaN"):
                values[key] = None
            else:
                try:
                    number = float(raw)
                    values[key] = int(number) if number.is_integer() else number
                except (ValueError, TypeError):
                    values[key] = raw
        result.append(values)
    return result


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.annotated_cues")
