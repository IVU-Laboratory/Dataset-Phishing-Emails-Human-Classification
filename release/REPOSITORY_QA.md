# Repository verification — 2026-11-17

This document covers the **reproducible baseline release**, not a completed human-validated research deposit.

- **Stimuli:** 36 (18 phishing, 18 genuine), all identifiers distinct.
- **Feature columns:** 142, aligned byte-for-byte in catalog, CSV header and Excel header.
- **Excel:** a single worksheet (`EmailFeatures`), 36 data rows.
- **Acquisition-method allocation:** 81 deterministic; 54 LLM-assisted HITL protocol; seven study metadata.
- **Review template:** 1,944 distinct email-feature slots (36 × 54), all human ratings and consensus blank. 828 contextual model-candidate values are populated from an authenticated, source-checked model-vote archive; no model candidates are invented for the remaining 1,116 slots.
- **Recorded LLM evidence:** 23 semantic dimensions, three readings by one assistant; 2,484 individual judgments, 808 unanimous and 20 two-of-three outcomes.
- **Baseline reproduction:** exact CSV byte match after rerunning the pipeline from the bundled input and mapped HTML. SHA-256 `77c6ca6dd6221ca3b4c04c3d32d9fe6239534de2bd3f0468c2819543f57f0280`.
- **Tests:** 29 Python unit tests passed.
- **Safety gate:** requesting a finalized release with an incomplete review form fails before any validated output directory is created.
- **Scientific scope:** no participant behavioral records, no EML/MIME, no website access or network validation.

The fully reviewed 54-feature consensus file and complete model-vote evidence must be supplied by the study team before `tools/finalize_release.py` can issue a validated export. This is a methodological and data-evidence requirement, not an additional feature family.
