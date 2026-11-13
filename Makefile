.PHONY: sync test repro dictionary pull push

sync:
	uv sync

test:
	uv run python -m unittest discover -s tests -v

repro:
	uv run dvc repro

dictionary:
	uv run python -m email_features.dictionary

pull:
	uv run dvc pull

push:
	uv run dvc push
