# Email Features: reproducible extraction and human-in-the-loop annotation

The repository provides a **36-stimulus, 142-column** email feature dataset and an executable Python pipeline. The stimuli are purpose-built HTML representations (18 phishing, 18 genuine), not raw EML messages. Each email has a unique `id`. Participants' psychometric data and their responses are **not included**; the response data can be joined separately using the email identifier.

## One feature schema, two acquisition methods

| Acquisition class | Fields | Definition |
|---|---:|---|
| Deterministic extraction | **81** | Fixed Python functions compute text, HTML, URL, lexicon, readability and lexical sentiment descriptors. |
| LLM-assisted Human-in-the-Loop (HITL) annotation | **54** | Model proposals, independent review by two human assessors, and consensus adjudication for every judgment-dependent field. |
| Study metadata | **7** | Identifiers, ground-truth class, pairing, displayed sender and subject information. |
| **Total** | **142** | One row per email, one Excel worksheet. |

The 54 HITL features are organized by **what they mean**, not by when or from which intermediate dataset they were obtained: four categorical email descriptors; 27 presentation/content cue indicators and counts; and 23 contextual semantic, persuasion, emotion and sentiment labels. Each feature has an operational definition, permitted value set and method tag in [`feature_catalog.json`](feature_catalog.json). The Markdown [`FEATURE_DICTIONARY.md`](FEATURE_DICTIONARY.md) is generated from that catalog and follows the exact column order in `release/EmailFeatures.csv` and `release/EmailFeatures.xlsx`.

**Release status:** The distributed Excel/CSV is a *reproducible baseline*, **not** certified as a completely human-adjudicated 54-feature release. The complete independent reviewer A/B ratings and adjudicated consensus file are not bundled. A 23-feature three-reading LLM archive is included; candidate model votes for other judgment fields can be generated with the API implementation. No model output is represented as independent human judgment. The fully validated export command refuses incomplete human review. Refer to [`release/RELEASE_STATUS.json`](release/RELEASE_STATUS.json) and [`docs/HITL_RELEASE_CHECKLIST.md`](docs/HITL_RELEASE_CHECKLIST.md). These notes describe evidence needed to verify the publication release without narrating intermediate development versions or implying completed reviews that are not recorded.

## Files and feature modules

| Module | Fields | Content |
|---|---:|---|
| `features/context.py` | 11 | Seven experiment attributes and four annotated descriptors |
| `features/annotated_cues.py` | 27 | Visual, sender, linguistic and social-engineering cues |
| `features/text.py` | 22 | Text composition and patterns |
| `features/html.py` | 13 | HTML and interaction structure |
| `features/urls.py` | 30 | Address morphology, hyperlinks and destination cues |
| `features/lexical.py` | 10 | Thematic lexicon matching |
| `features/readability.py` | 4 | Readability and spelling-resource counts |
| `features/sentiment.py` | 2 | Continuous lexicon sentiment |
| `features/semantic_dimensions.py` | 12 | Ordinal contextual semantics |
| `features/persuasion.py` | 6 | Persuasion indicators |
| `features/emotions.py` | 5 | Emotion indicators and categorical semantic sentiment |

`coded_prompts.py` / `coded_engine.py` / `coded_runtime.py` define model proposals for the 31 categorical/cue fields, while `semantic_prompts.py` / `semantic_engine.py` / `semantic_runtime.py` implement the contextual 23. **Both use the same three lenses**: holistic, conservative and contextual. The lenses are separate readings of one configured model, not independent AI agents or human raters. The two schema-specific engines are joined by **one independent human-review gate** in `tools/human_annotation_review.py` and `run_pipeline.py`.

## Install

Requires Python 3.11+.

```bash
python -m pip install -r requirements.txt
```

OpenAI API use is optional and incurs cost. Install `openai` and `pydantic` for API annotation and set `OPENAI_API_KEY` privately. The software does not browse links, execute JavaScript or inspect MIME headers, DNS/WHOIS, live domains or external websites.

## Rebuild the source baseline offline

```bash
python run_pipeline.py data/emails.csv /tmp/EmailFeatures_baseline.xlsx \
  --source zip --html-zip data/emails.zip --html-map assets/html_mapping.csv \
  --coded-method source --semantic-method recorded \
  --csv-output /tmp/EmailFeatures_baseline.csv \
  --manifest /tmp/baseline_run.json
```

This command **imports the baseline values** for the 31 categorical/cue fields and replays archived *model candidate* annotations for 23 contextual fields. It reproduces the included matrix; it **does not execute or prove the complete HITL review**. `--coded-method none --semantic-method none` produces empty HITL columns for a strict deterministic-only check.

## Produce candidate annotations through the current model implementation

```bash
python run_pipeline.py data/emails.csv /tmp/EmailFeatures_proposals.xlsx \
  --source zip --html-zip data/emails.zip --html-map assets/html_mapping.csv \
  --coded-method openai --coded-votes-output private/cue_votes.json \
  --semantic-method openai --semantic-votes-output private/context_votes.json \
  --model YOUR_SUPPORTED_MODEL --csv-output /tmp/EmailFeatures_proposals.csv
```

This run requests **three readings for each email per schema** (not 54 separate model calls). The two vote JSONs are dated, identify the model, and contain the per-stimulus source hash and proposals. Their outputs are candidates, **not validated labels**. The current prompt specifications are in `coded_prompts.py` and `semantic_prompts.py`.

For offline replay of model candidate votes, specify `--coded-method recorded --coded-votes-file private/cue_votes.json` and `--semantic-method recorded --votes-file private/context_votes.json`.

## Two-person review, adjudication and final export

Produce the unified form with one slot for each of **36 × 54 = 1,944** email–feature combinations:

```bash
python tools/make_review_template.py release/EmailFeatures.csv private/review.csv \
  --coded-votes-file private/cue_votes.json \
  --semantic-votes-file private/context_votes.json
```

If no cue-vote archive exists, omit `--coded-votes-file`: unavailable candidate proposals remain blank rather than inferred from the baseline. All populated proposals are reconstructed from the **recorded and SHA-verified model votes**. To use the bundled semantic vote record, omit `--semantic-votes-file` (the default); to use newly generated semantic votes, supply the explicit archive path. The template **never pre-fills existing baseline values, reviewer A, reviewer B, or consensus**. Assessors should review the same operational rubric and the rendered email when visual cues are involved, enter their decisions independently before discussion, and adjudicate every disagreement. For fields that cannot be assessed from the available HTML/visual information, use `NA` and supply an explanatory note. Keep the actual review records available for verification, while protecting any personal information.

After completing the entire review grid, run:

```bash
python run_pipeline.py data/emails.csv private/EmailFeatures_HITL.xlsx \
  --source zip --html-zip data/emails.zip --html-map assets/html_mapping.csv \
  --coded-method source --semantic-method recorded \
  --human-ratings private/review.csv \
  --review-report private/review_statistics.json \
  --csv-output private/EmailFeatures_HITL.csv \
  --manifest private/validated_manifest.json
```

The validated output **overrides all 54 HITL fields** with supplied consensus decisions and retains the 81 deterministic fields plus seven study attributes. Incomplete grids, invalid labels and incorrect IDs cause a hard failure. Category-wise raw agreement and Cohen's kappa are computed from independent **pre-discussion** reviewer labels (quadratically weighted for ordinal/count scores where applicable). Kappa may be undefined for constant categories. Do not report invented, pooled or post-consensus inter-rater statistics.

For an **auditable final journal export**, both recorded model-vote archives and the completed reviewer grid can be checked and packaged together:

```bash
python tools/finalize_release.py \
  --coded-votes-file private/cue_votes.json \
  --semantic-votes-file private/context_votes.json \
  --human-ratings private/review.csv \
  --output-dir private/validated_release_v1
```

This stronger command verifies that every displayed `llm_proposal` in the review form matches a model-vote majority bound to the exact email source, checks all human decisions, produces the validated CSV/XLSX and creates a checksum manifest. It does not purport to verify that humans worked independently; study authors must document that separately. Publish **the actual validated output** with its code version, consensus evidence/accessible audit path, checksums, and correct limitations; do not mislabel `release/EmailFeatures.*` from this baseline as having completed that workflow.

## Verification and scope

```bash
python -m unittest discover -s tests -v
python generate_dictionary.py
python tools/build_technical_validation.py
```

See [`docs/ANNOTATION_PROTOCOL.md`](docs/ANNOTATION_PROTOCOL.md), [`docs/HITL_RELEASE_CHECKLIST.md`](docs/HITL_RELEASE_CHECKLIST.md), and [`docs/SCIENTIFIC_DATA_METHODS_DRAFT.tex`](docs/SCIENTIFIC_DATA_METHODS_DRAFT.tex). The output contains content-derived labels, not measurements of participants' emotions or actual clicks. Technical attributes requiring real mail routing, downloaded attachments or network authentication cannot be established from simulated HTML alone. Any public release of third-party imagery or participant records must satisfy legal/ethics requirements.
