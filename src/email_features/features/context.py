"""Email identifier, sender and study-context fields supplied with each record."""

from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["Email context and experimental labels"]


def compute(rows, cfg):
    result = []
    for row in rows:
        values = {}
        for key in FIELDS:
            raw = row.get(key)
            if raw in (None, "", "NULL", "null", "NaN"):
                values[key] = None
            elif key in ("phishing", "counterpart", "counterpart_email_id"):
                try:
                    values[key] = int(raw)
                except (ValueError, TypeError):
                    values[key] = raw
            else:
                values[key] = raw
        result.append(values)
    return result


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.context")
