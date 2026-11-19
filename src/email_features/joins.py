"""Many-to-one joins on string keys, with the checks that make them safe."""


def verify_keys(features, responses, *, email_key="id", response_key="email_id"):
    """Check that the lookup keys are unique and report how many response keys match them."""
    if features.empty:
        raise ValueError("Feature dataset is empty")
    if email_key not in features.columns:
        raise ValueError("Missing email key: " + email_key)
    if not responses.empty and response_key not in responses.columns:
        raise ValueError("Missing response key: " + response_key)
    ids = features[email_key].str.strip()
    if (ids == "").any() or ids.duplicated().any():
        raise ValueError(f"Lookup keys ({email_key}) must be unique and nonempty")
    foreign = responses[response_key].str.strip()
    blank = foreign == ""
    matched = foreign.isin(ids)
    unmatched = ~blank & ~matched
    return {
        "lookup_rows": len(ids),
        "response_rows": len(foreign),
        "matched_response_rows": int(matched.sum()),
        "unmatched_response_rows": int(unmatched.sum()),
        "blank_foreign_keys": int(blank.sum()),
        "unknown_keys": sorted(set(foreign[unmatched])),
        "key_matching": "string; exact match after trimming external whitespace",
        "join_cardinality": "many-to-one (responses -> lookup table)",
    }


def perform_join(
    features, responses, *, email_key="id", response_key="email_id", prefix="stimulus_"
):
    """Many-to-one join of `features` onto `responses` (one output row per response).

    `prefix` is prepended to every looked-up column (the lookup key is not repeated);
    an empty prefix keeps the original names, and any name collision raises ValueError.
    """
    report = verify_keys(features, responses, email_key=email_key, response_key=response_key)
    if report["unmatched_response_rows"] or report["blank_foreign_keys"]:
        raise ValueError(
            f"Cannot join on {response_key}: missing/unmatched foreign keys; inspect validation report"
        )
    looked_up = (
        features.drop(columns=email_key)
        .add_prefix(prefix)
        .set_axis(features[email_key].str.strip())
    )
    keyed = responses.set_axis(responses[response_key].str.strip())
    return keyed.join(looked_up, validate="many_to_one").set_axis(responses.index)
