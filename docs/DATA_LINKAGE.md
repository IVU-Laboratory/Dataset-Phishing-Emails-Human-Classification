# Linking the email stimulus dataset to participant responses

The email stimulus feature table and participant-response table are **separate datasets**. No participant behavior is included in this release. The two datasets can be linked only when the response dataset has been obtained and authorized for processing.

## Relationship

- `EmailFeatures.id` is a unique **string** identifying one email stimulus.
- The participant-response file must contain a corresponding foreign key (for example `email_id`).
- Each participant may respond to multiple emails, and the same email may have many participant-response records. The expected relationship is `responses (many) → email features (one)`.
- Never use `participant_id`, trial index, message position, or a row index as a substitute for an email ID without verifying the study's schema.
- Preserve leading zeros and other ID characters. Keep the two source tables unchanged.

## Validate first

```bash
uv run python -m email_features.tools.validate_participant_join data/processed/EmailFeatures.csv /secure/location/participant_responses.csv \
  --response-key email_id --report /secure/location/join_qa.json
```

Optional materialized join (only in an authorized, controlled environment):

```bash
uv run python -m email_features.tools.validate_participant_join data/processed/EmailFeatures.csv /secure/location/participant_responses.csv \
  --response-key email_id --report /secure/location/join_qa.json \
  --join-output /secure/location/analysis_join.csv
```

The utility checks unique email IDs, unmatched and blank keys, and reports the match count. Any missing key or unknown email ID prevents creating a joined dataset. New columns from the email table are prefixed `stimulus_` to avoid name collisions. The response file is never modified.

## Experimental interpretation

The phishing label is a stimulus class, not a participant outcome. If warnings or feedback can differ by participant or trial, those conditions must be joined from the **trial-level** response file, not assigned once per email. Later analyses should account for clustering by both participant and email/stimulus, depending on the study design.

The participant file and any joined derivatives are **not part of the public release by default**. First verify ethics approval, consent, re-identification risk, and institutional data-sharing requirements. If released, participant responses need their own data dictionary, access statement, and privacy review. Avoid adding identifiers to this repository prematurely.
