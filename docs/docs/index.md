# email-features documentation

## Description

Python pipeline that builds the three released tables (`emails.csv`, `users.csv`, `users_responses_to_emails.csv`) of the dataset of phishing email classifications and user responses. The dataset and its variables are described in the paper; see the repository README for how the software works.

## Commands

The Makefile contains the central entry points for common tasks.

* `make sync` installs the environment with uv.
* `make pull` / `make push` download / upload the DVC-tracked data.
* `make repro` runs the whole pipeline (`dvc repro`).
* `make lint` / `make format` check / format the code with ruff.
* `make docs` / `make docs-serve` build / serve this documentation.
