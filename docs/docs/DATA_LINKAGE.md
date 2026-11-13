# Linking participant responses to users and email stimuli

`EmailFeatures.csv` describes the 36 email stimuli only; it contains no participant data. The final `join_responses` pipeline stage links it to the participant data and writes the released file **`data/processed/EmailUserResponses.csv`**.

## Inputs and relationship

| Table | File | Grain | Key |
|---|---|---|---|
| Responses (pivot) | `data/raw/emails_users_pivot.csv` | one row per user-email response | `ID` (unique), `user_id`, `email_id` |
| Users | `data/raw/users.csv` | one row per participant | `user_id` (unique) |
| Email features | `data/processed/EmailFeatures.csv` | one row per email stimulus | `id` (unique string) |

- The pivot table is the **base** of the join: every pivot row is kept, and one user row and one email-feature row are attached to it. Responses → users and responses → emails are both many-to-one.
- A user can respond to many emails and an email has many responses. Users without any response in the pivot table do not appear in the joined file; they are listed in the report.
- The pivot table also carries an `id` column that equals `email_id` on every row. It is kept unchanged.
- Never use a row index or message position as a substitute for `email_id`. Keys are matched as strings after trimming surrounding whitespace.
- The source tables are never modified.

## Column names

The prefixes are set in `params.yaml` under `join_responses`; an empty string means no prefix for that table.

| Parameter | Default | Applies to |
|---|---|---|
| `pivot_prefix` | `""` | the pivot columns (`ID`, `user_id`, `user_confidence`, `user_classification`, `email_id`, `id`) |
| `user_prefix` | `"user_"` | the `users.csv` columns, e.g. `user_total_accuracy`, `user_age`, `user_bfi_extraversion` |
| `stimulus_prefix` | `"stimulus_"` | the `EmailFeatures.csv` columns, e.g. `stimulus_phishing`, `stimulus_subject` |

The join key of each lookup table is not repeated. If a prefix choice makes two columns share a name, the stage fails instead of overwriting one.

## Checks and report

The stage fails, and writes no joined file, if any of these hold: a blank or unmatched `user_id` or `email_id`, a duplicate `ID` in the pivot table, duplicate or blank keys in the users or email tables, or a column-name collision. When it succeeds it writes `reports/RESPONSE_JOIN.json` with the row counts, key checks, the prefixes used, the users without responses, and the duplicate (user, email) pairs.

## Duplicate response rows

Some (`user_id`, `email_id`) pairs occur more than once in the pivot table, with distinct `ID` values. They are **kept**, so the joined file has exactly as many rows as the pivot table. `RESPONSE_JOIN.json` lists each pair and its pivot `ID`s. Decide in the analysis whether these repeats are legitimate repeated responses or should be collapsed.

## Interpretation

The phishing label is a stimulus class, not a participant outcome. `user_classification` and `user_confidence` are the participant's response to that stimulus. Participant-level variables repeat across all of a user's rows, and stimulus-level variables repeat across all responses to an email, so later analyses should account for clustering by both participant and email.

## Release

`EmailUserResponses.csv` is part of the released data. Before depositing it, confirm ethics approval, consent, re-identification risk (age, gender and scale scores together are quasi-identifiers) and the data-sharing requirements of the institution. The users and pivot tables need their own data dictionary; the pivot and users columns are not described in `FEATURE_DICTIONARY.md`, which covers the email features only.

## Standalone validation

`email_features.tools.validate_participant_join` remains available for checking and joining any other response file against `EmailFeatures.csv`; it joins with the `stimulus_` prefix by default.
