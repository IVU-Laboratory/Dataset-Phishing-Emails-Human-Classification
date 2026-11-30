# Email Stimulus Feature Extraction

Code that builds the three released tables of the dataset of phishing email classifications and user responses: `emails.csv`, `users.csv` and `users_responses_to_emails.csv`. The process, the rationale, the feature definitions and the technical validation are described in the paper; this README only explains how to run the pipeline.

## Clone

```bash
git clone https://github.com/IVU-Laboratory/Dataset-Phishing-Emails-Human-Classification.git
cd Dataset-Phishing-Emails-Human-Classification
```

## Setup

Requirements: [uv](https://docs.astral.sh/uv/) and Python 3.11 or later (`.python-version` pins 3.13; uv installs it if needed).

```bash
uv sync          # runtime and dev dependencies, including DVC
```

The default pipeline runs offline and needs no API key.

## Get the data

Raw inputs, external resources and pipeline outputs are versioned with [DVC](https://dvc.org); git only stores the small `.dvc` pointers and `dvc.lock`. The DVC remote (DagsHub, set in `.dvc/config`) is public:

```bash
uv run dvc pull
```

## Run the pipeline

```bash
uv run dvc repro            # run the stages that are out of date
uv run dvc repro --force    # rebuild every stage from the raw data
uv run dvc dag              # show the stage graph
```

Right after `dvc pull`, `dvc repro` should report that the pipeline is up to date. After `dvc repro --force`, `uv run dvc diff` and `git status` should show no change in `data/dist/` and `reports/`: no stage uses randomness, so the outputs are reproduced exactly. All settings are in `params.yaml`; the stages are defined in `dvc.yaml`.

The 23 semantic fields of `emails.csv` are reviewed by people. Their decisions are provided in `data/external/human_ratings_semantic23.csv` (fetched by `dvc pull`), so the pipeline does not stop at the review step.

### Outputs

| Path | Content |
|---|---|
| `data/dist/emails.csv`, `users.csv`, `users_responses_to_emails.csv` | The three released tables |
| `reports/TECHNICAL_VALIDATION.{json,md}` | Statistics used in the Technical Validation section |
| `reports/HUMAN_AGREEMENT_23.json`, `reports/Supplementary_Table_S1.csv` | Agreement of the human review of the semantic fields |
| `reports/figures/*.pdf` | Figures of the paper |
| `data/interim/` | Intermediate results of each stage |

### Run a single stage

Each stage is a script in `src/email_features/pipeline/` named after its DVC stage:

```bash
uv run python -m email_features.pipeline.<stage> --help
```

## Repository layout

```
├── data
│   ├── raw/            <- Original input data (DVC)
│   ├── external/       <- Mappings, recorded annotations, human ratings (DVC)
│   ├── interim/        <- Intermediate outputs (DVC)
│   └── dist/           <- The three released tables (DVC)
├── reports             <- Technical validation, review agreement, figures
├── src/email_features  <- Library; pipeline/ has one script per DVC stage
├── dvc.yaml            <- Pipeline stages
└── params.yaml         <- Pipeline parameters
```

## Optional: language-model annotation

Not needed to reproduce the released data: by default, the semantic labels are replayed from recorded readings and the coded labels from the study CSV. To produce new model proposals instead, run `uv sync --extra openai`, copy `.env.example` to `.env`, set `OPENAI_API_KEY`, and set `annotate_semantic.method: llm` and `llm.model` in `params.yaml`. This sends the email text to the provider and incurs API charges. Proposals for the semantic fields must be reviewed by people before they replace the released values.
