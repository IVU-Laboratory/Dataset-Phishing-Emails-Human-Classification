# Curated simulated-email feature dataset — Scientific Data candidate release

This repository produces **only 142 curated columns** (11 study metadata/labels and 131 feature/annotation columns) for **36 simulated HTML emails**. The output workbook contains **one worksheet only** (`EmailFeatures`), with one row per message. The contents are selected for reusable data description rather than classification or a specific behavioral hypothesis.

Read [FEATURE_DICTIONARY.md](FEATURE_DICTIONARY.md) before analyzing the measures. The exact decisions for all original 555 fields are in `curation_555.json`, and their extracted definitions in `feature_schema.json`. Source code is split by feature family, each with a stand-alone `compute(rows,cfg)` entry point.

## Inputs

- `data/emails_data_only.csv`: the 36 original study records, including subject, sender fields, study-supplied annotations and HTML `content`. The original file is **not modified**.
- `data/emails.zip`: the corresponding individual original HTML email files (not MIME/EML).
- `assets/study_html_mapping.csv`: explicit one-to-one ID-to-HTML filename mapping, checked against visible text.
- `assets/recorded_semantic_votes.json`: prior three same-assistant readings for the 23 contextual semantic labels; SHA-256 text hashes prevent replay on modified email sources.
- `assets/lexicons.json`: frozen English thematic lexicons.
- `assets/public_suffix_list.dat`: bundled public-suffix snapshot (not a live service).
- `assets/TabellaFeature_originale.xlsx` and `assets/greco_catalog.json`: provenance of the **148** original Greco feature candidates. The subset requiring DNS/WHOIS/EML/remote websites is **not fabricated**.

## Quick start — reproduce the released one-sheet Excel offline

From this directory:

```bash
python -m pip install -r requirements.txt
python run_pipeline.py data/emails_data_only.csv ScientificData_Email_Features.xlsx \
    --source zip --html-zip data/emails.zip \
    --html-map assets/study_html_mapping.csv \
    --semantic-method recorded \
    --votes-file assets/recorded_semantic_votes.json \
    --csv-output ScientificData_Email_Features.csv \
    --audit-json verification_manifest.json
```

No network requests are performed. The script refuses to overwrite an existing file unless `--overwrite` is supplied. The exported `ScientificData_Email_Features.xlsx` contains exactly **one worksheet** and **no 555-column audit sheets**.

For new data with the original CSV body field, use `--source csv`. The `--semantic-method recorded` option works **only** when the subject and normalized HTML text match the bundled 36-study-email source hashes. It will reject new or changed emails.

## Modularity

| Source | Output category |
|---|---|
| `textual_features.py` | Body/subject lengths, typography, personal references |
| `html_features.py` | HTML tags, web links, CTA, visible URL mismatch, button-like anchors |
| `url_features.py` | Offline domain/URL syntax metrics, across all links |
| `lexical_features.py` | Ten thematic English phrase-count lexicons |
| `readability_features.py` | English readability and dictionary-unknown tokens |
| `greco_body_features.py` | Explicit Greco family body statistics without external lookups |
| `tone_features.py` | TextBlob lexicon polarity and subjectivity |
| `semantic_features.py` | Previously recorded triplets or new OpenAI API triplets |
| `run_pipeline.py` | Integrates and projects the selected-only schema to one-sheet XLSX |
| `extract_*.py`, `core.py`, `prepare_sources.py` | Low-level pre-audited algorithms; some calculate temporary fields discarded before export |

### Future semantic modes

- `--semantic-method recorded`: reproducibly restores previously documented same-assistant triple judgments. **Not** independent human validation.
- `--semantic-method openai --model YOUR_MODEL_ID`: issues three fresh structured-output calls via OpenAI Responses API per message (requires `pip install openai pydantic` and `OPENAI_API_KEY`); no API calls were made to create this release. This transfers email content to the API; check privacy and permissions beforehand. Results need independent validation.
- `--semantic-method static`: computes all local technical, thematic lexical and TextBlob metrics, **but leaves the 23 contextual `sem_*_final` columns blank**, rather than pretending lexical matches are validated semantic ratings.
- `--semantic-method none`: likewise leaves contextual ratings blank, without making LLM calls.

Example for a new CSV without an LLM:

```bash
python run_pipeline.py new_emails.csv new_emails_features.xlsx \
    --source csv --semantic-method static
```

Example for future API processing (DO NOT commit API keys):

```bash
export OPENAI_API_KEY='YOUR_API_KEY_IN_YOUR_ENVIRONMENT'
python -m pip install 'openai>=2.0' 'pydantic>=2.0'
python run_pipeline.py new_emails.csv new_emails_features.xlsx \
    --source csv --semantic-method openai --model YOUR_MODEL_ID
```

The API mode is **implemented but has not been exercised against a live service**; a mock can check the integration protocol but cannot guarantee compatibility with an unverified future model identifier. No participant behaviors are present in the source file. `phishing` is an **outcome label for email class**, not a text feature; separate from predictors.

## Validation and reproducibility

Run:

```bash
python -m unittest discover -s tests -v
```

The tests verify curated column coverage, one-sheet Excel output, reproducible source mapping, source-label preservation, strict recorded-vote hash validation, and the static mode's explicit missing-value semantics. The full results of the current execution are recorded in `verification_manifest.json` and `tests/test_run_results.json`.

**Study limitations:** 36 simulated study emails are not a naturalistic inbox sample; no MIME/EML or external domain/site properties exist; static HTML does not perfectly reflect user-visible CSS rendering; original study annotations were not independently revalidated. Previous assistant-created semantic majority labels were based on three repeated *readings by the same assistant with context access*, not three independent annotators; do not report a human inter-rater reliability score. For a peer-reviewed release, assess distribution rights to the message HTML, ethics/consent, and independently validate the AI-assisted labels.

Scientific Data submission requirements: <https://www.nature.com/sdata/publish/submission-guidelines> and <https://www.nature.com/sdata/policies/data-policies>.

### Run a category module independently

Every curated family module has an independent CLI with positional `INPUT.csv OUTPUT.csv`, appending only its own category's selected columns to the input. For example:

```bash
python url_features.py data/emails_data_only.csv url_only_features.csv \
    --source zip --html-zip data/emails.zip \
    --html-map assets/study_html_mapping.csv
```

To obtain the final **one-sheet XLSX**, use `run_pipeline.py` instead: individual CSV stage outputs are not additional worksheets and should not be mistaken for the published matrix. Modules share the same parsing, normalization and URL algorithms as the integrated pipeline.
