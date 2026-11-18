# Scientific Data: prerelease verification

The project contains **36 emails, 142 columns, 81 deterministic fields, 54 HITL-method fields, and 7 experimental metadata columns**. `FEATURE_DICTIONARY.md` is generated from the same ordered catalog used by Python.

## Verified software and baseline facts

- [x] One-sheet Excel and semicolon-delimited CSV preserve the feature schema.
- [x] Text, HTML, URL, lexical, readability and sentiment extractors are executable.
- [x] LLM proposal code exists for every judgment-dependent field, with typed responses and three perspectives from one model.
- [x] One human review / adjudication gate covers all 54 judgment fields.
- [x] Complete review is required before the validated export is accepted.
- [x] Email IDs and counterpart links can be checked independently of participant data.
- [x] Tests guard against fabricated human agreement and mismatched recorded model votes.

## Required for a fully validated deposit

- [ ] Archive true LLM model-vote records or transparently qualify any unavailable prompts/outputs.
- [ ] Supply complete, independently recorded reviewer A/B judgments and their adjudicated consensus, or explicitly qualify the limits of evidence if records are unavailable.
- [ ] Verify coding decisions based on rendered visual design, simulated HTML, attachments and alleged external-domain properties without overstating what is observable.
- [ ] Calculate reliability statistics only from the reviewer-specific pre-reconciliation data.
- [ ] Rebuild and version the validated 36×142 export, archive SHA256s and a provenance/validation manifest.
- [ ] Complete data ethics and redistribution-rights review, documentation, licensing and permanent deposit DOI.

**Scope:** Participant response and questionnaire tables remain separate and join via email ID; this repository alone is not a participant dataset. Classification is not an observed click. The current `release/` feature matrix is a baseline and is **not** a complete human-adjudicated 54-feature release.
