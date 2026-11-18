# Scientific Data Data Descriptor: pre-submission readiness review

This checklist reflects the present repository and distinguishes objective software checks from scientific/ethical evidence that must be supplied by the authors. It is **not** a claim of acceptance or of completed human validation.

## Verified in the current files

- [x] The 36 simulated HTML email stimuli are available in a source archive and matched to the input CSV through an explicit ID-to-file mapping.
- [x] There are 36 unique email IDs and 12 reciprocal counterpart pairs.
- [x] The machine-readable feature matrix has 142 columns and is distributed as a single comma-delimited UTF-8 CSV (`EmailFeatures.csv`).
- [x] The source scripts are separated into conceptual feature families and share one ordered catalog and dictionary.
- [x] The DVC pipeline supports offline deterministic extraction with a recorded semantic-label file; links are not fetched and HTML scripts are not executed.
- [x] `dvc.lock` records every stage input and output hash, and executable tests are available; the CSV can be reconstructed from the input HTML/CSV.
- [x] The automatic semantic annotations are described transparently as three readings by one assistant.
- [x] Every field declares its acquisition method: 81 deterministic, 54 human-in-the-loop (31 coded and 23 contextual semantic) and 7 study metadata.
- [x] One review and adjudication gate covers all 54 judgment fields, and a complete review is required before the validated export is accepted.
- [x] The `validate` stage records that the distributed matrix is a baseline and not a complete human-validated release.
- [x] The future participant-response join is documented and validated by a utility, but no participant responses have been assumed or merged.

## Author evidence required before calling this a validated public data release

- [ ] **Human review:** obtain all independent reviewer-A and reviewer-B labels plus consensus decisions for the 1,944 field/email pairs (36 emails × 54 fields), including the reported eight discrepancies. Compute per-field agreement and kappa from pre-consensus labels. Apply the consensus labels to a new dated/versioned table with `email_features.tools.finalize_release`. Do not describe the current matrix as human-adjudicated. See the [HITL release checklist](HITL_RELEASE_CHECKLIST.md).
- [ ] **Model proposals:** archive dated, hash-bound model-vote records for the 31 coded fields (the 23 semantic fields already have recorded same-assistant readings), or transparently qualify any unavailable prompts and outputs.
- [ ] **Visual and MIME cues:** verify coding decisions based on rendered design, attachments and external-domain properties without overstating what is observable from the HTML.
- [ ] **Original message-cue coding:** recover the operational coding instructions and evidence of quality control for the 27 existing coded variables (and original single-category persuasion/emotion labels); resolve unclear definitions before claiming independently verified annotations.
- [ ] **Ethics:** provide study approval/consent details and verify permission to redistribute simulated messages and future human response data. Human-derived participant data may require the journal's Human Data Checklist and a controlled-access route, depending on sensitivity.
- [ ] **Rights:** review brands, graphics, external HTML components, and any reused text or image assets. The source package does not itself establish permission to redistribute third-party material. Choose and record separate licenses as appropriate for code, metadata and message assets.
- [ ] **Metadata completeness:** document stimulus construction, experimental conditions, sampling/balancing, participant exposure protocol, and any warning conditions. The original CSV has warning fields with a constant or missing value; do not interpret those as participant-level intervention assignments.
- [ ] **Permanent deposit:** reserve an appropriate persistent repository record/DOI for the full data release and an archived version of the code; add real URLs to the manuscript's Data Records, Data Availability, and Code Availability sections.
- [ ] **Release citation/metadata:** fill real author names, institution, license, version, date, ORCID and DOI in a machine-readable citation file; do not ship placeholders as factual author metadata.

## Data Descriptor organization

Use the headings required by the journal: Background & Summary, Methods, Data Records, Technical Validation, Usage Notes as appropriate, Data Availability, Code Availability, References, and applicable ethics and author declarations. This dataset describes stimuli and their features; it does **not** yet contain participant-response data. Avoid presenting a feature-rich table as if it already demonstrates behavioral findings.

## Reviewer transparency

Avoid claiming that 3 API-based agents created the current ratings. API mode provides a reproducible optional *future* implementation; the recorded labels were created via the assistant. Do not label an unreviewed semantic table human-validated. For reproducibility, provide the actual codes, normalized source texts, prompts for new API runs, model identifiers/versions and dates when available, and the reviewer-specific review record after completion.

## Primary editorial sources

- https://www.nature.com/sdata/publish/submission-guidelines
- https://www.nature.com/sdata/policies/data-policies
- https://www.nature.com/sdata/policies/editorial-and-publishing-policies

These are guidance links, not a substitute for checking the applicable requirements on the date of submission.
