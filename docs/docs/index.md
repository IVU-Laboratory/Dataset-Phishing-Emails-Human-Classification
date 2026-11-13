# email-features documentation

## Description

A reproducible, offline-first Python pipeline for extracting linguistic, HTML, URL, lexical, readability and sentiment descriptors from **simulated HTML email stimuli** (18 genuine and 18 phishing), and for attaching contextual semantic, persuasion and emotion labels.

The dataset has 142 fields in one comma-delimited UTF-8 CSV file (`EmailFeatures.csv`). See the [feature dictionary](FEATURE_DICTIONARY.md) for field definitions.

## Commands

The Makefile contains the central entry points for common tasks.

* `make sync` installs the environment with uv.
* `make pull` / `make push` download / upload the DVC-tracked data.
* `make repro` runs the whole pipeline (`dvc repro`).
* `make dictionary` regenerates the feature dictionary.
* `make lint` / `make format` check / format the code with ruff.
* `make docs` / `make docs-serve` build / serve this documentation.
