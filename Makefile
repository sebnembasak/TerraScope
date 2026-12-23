PYTHON ?= .venv/bin/python

.PHONY: install lint format typecheck test check models run

install:
	python3.12 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements-dev.txt
	$(PYTHON) -m pip install --no-deps -e .

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .

typecheck:
	$(PYTHON) -m mypy .

test:
	$(PYTHON) -m pytest

check: lint typecheck test
	$(PYTHON) -m ruff format --check .

models:
	$(PYTHON) -m scripts.train_models

run:
	$(PYTHON) -m flask --app terrascope.wsgi run --debug
