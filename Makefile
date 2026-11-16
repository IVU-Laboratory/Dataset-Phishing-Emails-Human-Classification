.PHONY: sync test repro dictionary pull push lint format docs docs-serve

sync:
	uv sync

test:
	uv run python -m unittest discover -s tests -v

repro:
	uv run dvc repro

dictionary:
	uv run python -m email_features.stages.dictionary

pull:
	uv run dvc pull

push:
	uv run dvc push

## Lint using ruff (use `make format` to do formatting)
lint:
	uv run ruff format --check
	uv run ruff check

## Format source code with ruff
format:
	uv run ruff check --fix
	uv run ruff format

## Build the documentation site
docs:
	cd docs && uv run mkdocs build

## Serve the documentation locally
docs-serve:
	cd docs && uv run mkdocs serve
