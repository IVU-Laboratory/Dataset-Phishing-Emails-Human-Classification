# Getting started

1. Install the environment (Python 3.11+, managed with [uv](https://docs.astral.sh/uv/)):

        make sync

2. Download the raw and external data from the DVC remote:

        make pull

3. Build the dataset, running every stage in `dvc.yaml`:

        make repro

The final dataset is written to `data/processed/EmailFeatures.csv`.
