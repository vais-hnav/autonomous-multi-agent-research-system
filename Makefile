.PHONY: check format format-check health install lint test type

install:
	uv sync --all-groups

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

lint:
	uv run ruff check .

type:
	uv run mypy

test:
	uv run pytest

health:
	uv run openscholar-health

check: format-check lint type test
