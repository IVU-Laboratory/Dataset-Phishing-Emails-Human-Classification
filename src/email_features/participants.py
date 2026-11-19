"""Participant classification measures, computed from the participants' own responses."""

import pandas as pd

METRICS = (
    "total_accuracy",
    "phishing_accuracy",
    "genuine_accuracy",
    "phishing_precision",
    "phishing_recall",
)
DECIMALS = 4
USER_KEY = "user_id"


def classification_metrics(responses, labels):
    """The five measures per participant, as floats.

    `responses` has `user_id`, `email_id` and `user_classification` (1: phishing, 0: legitimate);
    `labels` maps an email id to its ground-truth class. A measure whose denominator is zero
    (for example the precision of a participant who never answered phishing) is an error.
    """
    unknown = set(responses["email_id"]) - set(labels.index)
    if unknown:
        raise ValueError(f"Responses refer to unknown emails: {sorted(unknown)}")
    phishing = responses["email_id"].map(labels) == "1"
    answered_phishing = responses["user_classification"] == "1"
    counts = pd.DataFrame(
        {
            "responses": True,
            "correct": phishing == answered_phishing,
            "phishing": phishing,
            "legitimate": ~phishing,
            "answered_phishing": answered_phishing,
            "true_positive": phishing & answered_phishing,
            "true_negative": ~phishing & ~answered_phishing,
        }
    )
    counts = counts.groupby(responses[USER_KEY]).sum()
    if (counts[["phishing", "legitimate", "answered_phishing"]] == 0).any().any():
        raise ValueError(
            "A participant has no phishing, legitimate or phishing-classified response"
        )
    return pd.DataFrame(
        {
            "total_accuracy": counts["correct"] / counts["responses"],
            "phishing_accuracy": counts["true_positive"] / counts["phishing"],
            "genuine_accuracy": counts["true_negative"] / counts["legitimate"],
            "phishing_precision": counts["true_positive"] / counts["answered_phishing"],
            "phishing_recall": counts["true_positive"] / counts["phishing"],
        }
    )
