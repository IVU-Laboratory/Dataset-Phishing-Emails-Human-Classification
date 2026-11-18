# Unified annotation protocol for judgment-dependent email features

## The one HITL method

**All 54 judgment-dependent email-feature definitions** are governed by the same planned and implemented workflow: **LLM proposal → two independent human assessments → discrepancy adjudication → final consensus values**. Their grouping into message descriptors, presentation/content cues and contextual semantic dimensions is conceptual, not a distinction between annotation methods.

A separate deterministic pipeline calculates 81 features without human/LLM interpretation; seven experiment metadata fields are retained from the stimulus design. `feature_catalog.json` is the single source of truth for feature names, definitions, ordering and acquisition-method assignment.

## Stage 1 — LLM candidate coding

For each stimulus, the software supplies explicitly observable message material to the appropriate schema-specific model prompt. The `coded_*` implementation handles categorical descriptors and observable content/presentation cues (31 fields); the `semantic_*` implementation handles graded contextual semantics, persuasion flags, emotional cues and sentiment (23 fields). Both use the following three perspectives, **separate readings of one model**:

1. **Holistic:** overall content and intended communicative function, excluding phishing classification.
2. **Conservative:** explicit evidence; avoid assuming that a deadline implies scarcity or that mentioning a brand implies authority.
3. **Contextual:** only circumstances stated in the stimulus; no external assumptions.

Each pass returns typed fields and textual evidence when available. The model is not shown participant responses, authenticity ground truth or the baseline coded values; email HTML is treated as untrusted data. For message cues, displayed sender, subject, normalized visible body and local HTML are considered. The contextual semantic model uses subject and normalized visible text. A per-feature majority among three readings generates a **provisional candidate**; ties remain unresolved. Non-observable visual/MIME/domain claims may be null and should not be converted into a false negative.

**Important audit restriction:** The included `assets/semantic_votes.json` contains three recorded readings of one assistant for the 23 semantic fields, not independent agent judgments. A complete model-vote archive for the remaining 31 fields is **not** bundled. The current API workflow can produce and hash-bind new proposals for those fields. Do not represent the included baseline as a fresh API run or fabricate earlier missing logs.

## Stage 2 — Independent human ratings

The shared review schema contains **1,944 rows** (36 emails × 54 fields) and uses `reviewer_a`, `reviewer_b` and `consensus` as distinct required columns. Two human reviewers apply the same operational coding rubric and inspect original stimuli, including rendered visuals when the label requires them. Both record their assessment before comparing responses. Showing the model candidate to both reviewers is compatible with independent *human* review, provided the assessments are independently recorded before discussion.

The reviewer form does not copy baseline values into independent judgment cells, and it does not fabricate unavailable model proposals. `NA` is supported for explicit unobservability with a reason. The adjudication stage records the final label even when reviewer ratings differ.

## Stage 3 — Quality controls and final dataset

`tools/human_annotation_review.py` checks valid value types, completeness, every expected stimulus–feature pair and one consensus per record. It calculates per-field raw agreement and Cohen's kappa on **pre-discussion A/B ratings** (quadratic weighted for ordered integer scales); no pooled kappa is computed across different types. Some kappas can be undefined with constant categories. `run_pipeline.py --human-ratings` rejects any incomplete evidence and replaces **all 54** judgment fields with the supplied consensus. The seven study metadata and 81 deterministic fields are unchanged.

The code *cannot prove* that human assessors were independent, that screenshots were inspected or that all labels are correct solely from a completed CSV. The research team should archive actual reviewer records, an operational coding rubric, dated model prompts/version, any available model response traces, adjudication outcomes and review of unobservable visual/attachment claims.

## What the current release does and does not certify

The provided `release/EmailFeatures.csv` and `.xlsx` reproduce the source matrix in 142 columns. The release **does not include a complete human A/B and adjudication audit** across all 54 fields; it must not be labelled as a completed fully validated HITL output merely because the software implements the method. For the final deposit, run the required review, generate the validated export, freeze its checksum and update the artifact-level `release/RELEASE_STATUS.json` from genuine evidence.

The *reported* 89% agreement and eight discrepancies cannot by themselves establish Cohen's kappa or prove that the new complete 1,944-slot review has been documented. Only use numerical human-agreement results derived from actual independent paired reviewer ratings. LLM agreement (808 unanimous / 20 majority for 23 semantic categories over 36 emails) is a model-proposal statistic, not human-rater agreement.
