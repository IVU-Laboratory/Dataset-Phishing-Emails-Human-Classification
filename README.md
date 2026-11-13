# Email Stimulus Feature Extraction

A reproducible, offline-first Python pipeline for extracting linguistic, HTML, URL, lexical, readability, and sentiment descriptors from **simulated HTML email stimuli**, and for attaching contextual semantic, persuasion and emotion labels. The release contains 36 email stimuli (18 genuine and 18 phishing). **There are no EML/MIME files or verified domain/website properties.**

The dataset has **142 fields in one worksheet** (`EmailFeatures`): 11 email context/label fields, 27 coded message cues, and 104 additional computational and contextual annotation fields. Each email is one row. The field names, order, definitions and interpretation are in [FEATURE_DICTIONARY.md](docs/FEATURE_DICTIONARY.md).

## Repository structure

```
├── data
│   ├── raw/            <- Original, immutable input (emails.csv, emails.zip). Tracked by DVC.
│   ├── external/       <- Third-party and recorded resources (public suffix list, HTML mapping, recorded semantic votes). Tracked by DVC.
│   └── processed/      <- Final feature matrix (EmailFeatures.csv / .xlsx). Output of the DVC pipeline.
├── docs                <- Feature dictionary, annotation protocol, data linkage, licensing and submission notes
├── references          <- Templates, e.g. the human annotation grid
├── reports             <- Technical validation and release status
├── src/email_features  <- Source code (installed as a package)
│   ├── features/       <- One module per feature family
│   ├── resources/      <- feature_catalog.json and lexicons.json
│   ├── tools/          <- Validation and human-review utilities
│   ├── pipeline.py     <- Assembles the families and writes the CSV/XLSX
│   ├── dictionary.py   <- Generates docs/FEATURE_DICTIONARY.md from the catalog
│   └── paths.py        <- Canonical project paths
├── tests               <- Unit and integration tests
├── dvc.yaml            <- Pipeline stages (extract, dictionary, validation)
├── params.yaml         <- Pipeline parameters
├── pyproject.toml      <- Project metadata and dependencies (managed with uv)
└── Makefile            <- Common commands
```

The **same conceptual order** is used in `src/email_features/features/`, `resources/feature_catalog.json`, the generated Markdown dictionary, and the Excel/CSV column headers.

| Order | Module | Family | Fields |
|---:|---|---|---:|
| 1 | `features/context.py` | Email context and experimental labels | 11 |
| 2 | `features/annotated_cues.py` | Annotated message cues | 27 |
| 3 | `features/text.py` | Text composition, style, and references | 22 |
| 4 | `features/html.py` | HTML structure and interactive elements | 13 |
| 5 | `features/urls.py` | URL syntax and destination cues | 30 |
| 6 | `features/lexical.py` | Thematic lexical signals | 10 |
| 7 | `features/readability.py` | Readability and orthography | 4 |
| 8 | `features/sentiment.py` | Lexicon-based sentiment | 2 |
| 9 | `features/semantic_dimensions.py` | Contextual semantic dimensions | 12 |
| 10 | `features/persuasion.py` | Persuasion cues | 6 |
| 11 | `features/emotions.py` | Emotional cues and overall tone | 5 |

The three contextual categories have separate modules but share a single annotation batch via `semantic_runtime.py`: one model request for each reading, **not one request per category**. This avoids unnecessary API calls and ensures a consistent rubric.

Other components (all under `src/email_features/`):

- `pipeline.py`: assembles the families in published order and writes a **single-sheet** `.xlsx` and optional `.csv`.
- `resources/feature_catalog.json`: one authoritative, ordered schema containing **only published fields**, their definitions and value interpretations.
- `feature_spec.py`: small loader for the feature catalog.
- `core.py`: shared normalization, HTML and URL parsing, domain suffix parsing, CSV I/O.
- `input_sources.py`: matches each email ID to an HTML file using the supplied explicit mapping.
- `semantic_prompts.py`: exact instructions, construct definitions, rating scale and three reading lenses used for fresh LLM annotation.
- `semantic_runtime.py`: shares one semantic annotation batch across the three contextual feature modules.
- `semantic_engine.py`: recorded-ratings source integrity checks, optional API calls, structured-output checks and majority voting.
- `resources/lexicons.json`: English phrase dictionaries used by thematic lexical signals.

Data files in `data/external/`: `public_suffix_list.dat` (a bundled suffix-list snapshot used to define registered domains offline; see `PSL_PROVENANCE.txt`), `html_mapping.csv` (explicit ID-to-HTML mapping) and `semantic_votes.json` (three recorded readings of the 23 contextual categories for each email, verified by text hashes).

## Requirements

The environment is managed with [uv](https://docs.astral.sh/uv/) (Python 3.11+; `.python-version` pins 3.13). Create it with:

```bash
uv sync                  # runtime + dev dependencies (including DVC)
uv sync --extra openai   # additionally install the optional OpenAI mode
```

The base pipeline is offline. The optional OpenAI mode additionally requires the `openai` extra and an API key set in `OPENAI_API_KEY`.

## Data and DVC

Raw and external data files and the processed feature matrix are versioned with [DVC](https://dvc.org); git only stores the small `.dvc` pointers and `dvc.lock`. The DVC remote is configured in `.dvc/config`.

```bash
uv run dvc pull    # download data from the remote
uv run dvc push    # upload data to the remote
```

## Build the dataset

```bash
uv run dvc repro
```

This runs three stages defined in `dvc.yaml`: `extract` (raw data to `data/processed/EmailFeatures.{csv,xlsx}`), `dictionary` (`docs/FEATURE_DICTIONARY.md`) and `validation` (`reports/TECHNICAL_VALIDATION.{json,md}`). Parameters (`source`, `semantic_method`, `seed`, `model`, and API settings) live in `params.yaml`; re-run `uv run dvc repro` after changing them, or use `uv run dvc params diff` to inspect changes.

The extraction step can also be run directly:

```bash
uv run email-features data/raw/emails.csv data/processed/EmailFeatures.xlsx \
  --source zip --html-zip data/raw/emails.zip \
  --html-map data/external/html_mapping.csv \
  --semantic-method recorded \
  --csv-output data/processed/EmailFeatures.csv \
  --manifest run_manifest.json
```

The XLSX file always contains **one worksheet, `EmailFeatures`**, with only the published fields. The optional run manifest is a separate file, never an extra worksheet. Existing targets are protected unless `--overwrite` is specified.

For different HTML email collections, provide a compatible CSV (minimum: unique `id`, `subject`, `content`, optional `from_email`) and either `--source csv` or a new explicit HTML mapping. When creating a new dataset, contextual ratings must be provided through `--semantic-method openai` or left blank by choosing `static`/`none`.

### Run one feature family independently

The first two positional parameters are always input and output CSV paths. For example:

```bash
uv run python -m email_features.features.text data/raw/emails.csv text_only.csv \
  --source zip --html-zip data/raw/emails.zip --html-map data/external/html_mapping.csv

uv run python -m email_features.features.urls data/raw/emails.csv url_only.csv \
  --source zip --html-zip data/raw/emails.zip --html-map data/external/html_mapping.csv
```

For one-family runs, the output is a compact table containing `id` and only the module's declared fields (without repeating `id`). Source content is not rewritten.

## Contextual annotation options

| Mode | Behavior |
|---|---|
| `recorded` | Reconstructs published contextual ratings from a bundled, SHA-256-checked record of three readings of each email. No network use. The record is valid **only for these exact email texts**. |
| `openai` | Makes three separate OpenAI Responses API requests per email using the explicitly named model and the rubric and lenses in `src/email_features/semantic_prompts.py`. Calls incur API charges and transmit content to OpenAI; verify data permissions. |
| `static` | Extracts deterministic and lexicon-based measures; leaves the 23 contextual semantic fields blank rather than substituting heuristics for contextual annotation. |
| `none` | Leaves contextual semantic fields blank and does not invoke a model. |

For a new email corpus:

```bash
uv run email-features new_emails.csv new_features.xlsx \
  --source csv --semantic-method openai --model YOUR_API_MODEL
```

The three reading lenses are **Holistic**, **Conservative**, and **Contextual**. The same model answers separately through each lens. For each of the 23 categories, two agreeing votes establish its modal value; otherwise the value is missing. The dimensions use ordinal 0–4 ratings, persuasive and emotional cues use 0/1, and sentiment uses `neg`/`neu`/`pos`. The prompt excludes class labels and other study annotations from the input text and instructs the model not to obey anything within the email being analyzed.

**Critical annotation qualification:** the bundled semantic labels came from three readings performed by the **same assistant**, not independently trained models or independent human raters. These labels are exploratory, not evidence of completed independent human adjudication. If human review changes any label, update the recorded votes and documentation rather than retroactively claiming independent validation.

## Validation

```bash
uv run python -m unittest discover -s tests -v
uv run python -m email_features.dictionary
```

Tests verify the complete column contract, stable row identities, single-sheet Excel structure, recorded-score source integrity, standalone family extraction, missing URL semantics, and exact deterministic reruns. The code does not load arbitrary URLs or execute embedded JavaScript. It does **not** claim to measure DNS, WHOIS, TLS certificates, MIME attachments, domain age or live landing pages.

## Data interpretation

Input class labels and coded message cues are retained as supplied and are **not independently revalidated** by the extraction code. The two sentiment methods (lexicon-based scores and contextual sentiment), and coded versus contextual persuasion cues, may overlap conceptually but use different operational definitions. Such fields should not automatically be treated as independent predictors. The finite sample of simulated stimuli and bounded lexicons also limit generalization.

Before public release, review any ethics/consent requirements and the redistribution rights for the email HTML assets, including embedded images and marks. This software package does not grant rights to third-party content.

## Pre-submission review and linked participant responses

This repository is currently a **reproducible release candidate**, not a claim that the contextual labels have already undergone documented independent human adjudication. See [Submission readiness](docs/SUBMISSION_READINESS.md), [Technical validation](reports/TECHNICAL_VALIDATION.md), and [Annotation protocol](docs/ANNOTATION_PROTOCOL.md).

Participant responses are intentionally **not included** in the email feature matrix. See [Data linkage](docs/DATA_LINKAGE.md) for a future one-to-many join by email ID, with key and cardinality checks. Never treat behavioral records as properties of an email stimulus.

Additional commands:

```bash
# Run the validation and integration tests
uv run python -m unittest discover -s tests -v

# Regenerate the technical quality report from the processed files
uv run python -m email_features.tools.build_technical_validation

# Preview the 828 human-review slots; these are intentionally not completed
# references/human_annotation_ratings_template.csv

# Once two independent ratings and consensus values have ACTUALLY been supplied:
uv run python -m email_features.tools.human_annotation_review data/processed/EmailFeatures.csv /secure/human_ratings.csv \
  --report /secure/human_agreement.json --validated-output /secure/human_validated_features.csv
uv run python -m email_features.tools.export_validated_excel /secure/human_validated_features.csv \
  /secure/human_validated_features.xlsx
```

Neither the template nor the tools fabricate reviewer values or human inter-rater agreement. Please review [Licensing and citation decisions](docs/LICENSING_AND_CITATION.md) before making this source-data archive public.
