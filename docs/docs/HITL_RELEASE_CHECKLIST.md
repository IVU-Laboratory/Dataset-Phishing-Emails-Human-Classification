# Human-in-the-loop publication evidence checklist

This is a verification checklist for the **single 54-feature HITL methodology**. It does not classify features by intermediate development version.

- [x] Authoritative ordered catalog and feature definitions (`src/email_features/resources/feature_catalog.json`)
- [x] Deterministic extraction for 81 features; seven experimentally specified metadata columns
- [x] Two schema-specific model proposal engines (`annotate`, `code_annotate`) with shared holistic/conservative/contextual reading perspectives
- [x] Validation of model response types and majority-vote candidate formation
- [x] One 1,944-row review template covering **all** 54 judgment-dependent features
- [x] Validator that requires 2 independent human ratings and 1 adjudicated consensus for every email-feature pair before output
- [x] Per-feature pre-adjudication agreement and Cohen's kappa computation
- [x] Reproducible baseline data in `EmailFeatures.csv`
- [ ] Archive per-stimulus model-vote evidence for every judged field (23 fields already have recorded same-assistant readings; all new model runs must be dated and hash-bound)
- [ ] Obtain and retain authentic independent reviewer A/B entries for every intended published judgment
- [ ] Document reviewer blinding/independence and availability of rendered HTML for visual cues
- [ ] Retain the consensus and disagreement-resolution decisions and descriptions of any unobservable cue
- [ ] Calculate and quality-check pre-discussion agreement on the paired reviewer records
- [ ] Generate the **new** fully adjudicated CSV with `email_features.tools.finalize_release`, then check the 36×142 shape and SHA-256
- [ ] Update `reports/RELEASE_STATUS.json` to refer to that exact validated export, with its independent evidence hashes
- [ ] Update manuscript to reflect only the procedure and outcomes **actually evidenced for the published release**
- [ ] Verify permission to redistribute HTML/embedded resources; ethics/privacy and licensing; DOI and archived code version

Never construct retrospective votes or individual reviewer responses from consensus values. Never describe three readings from the same LLM as three independent human assessors. `NA` for unobservable evidence is not the same as a zero/negative cue.
