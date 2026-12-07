# Learning Paths

A service that takes a developer's current skills and a goal (a role, a project or a new stack) and returns a personal learning path they can work through step by step.

Built in **Python** for the Proxify "Go beyond your stack" challenge. The challenge brief is in [`docs/challenge/`](docs/challenge/), and the decisions behind the build are in [`.worklog/README.md`](.worklog/README.md).

## Stack

Python 3.13, uv, FastAPI, Pydantic v2, SQLModel on SQLite, pytest, ruff and mypy (strict).

## Run it locally

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run uvicorn learning_paths.main:app --reload
```

The app is then at http://127.0.0.1:8000 (web UI), with the JSON API under `/api` and its docs at http://127.0.0.1:8000/docs.

## Checks

```sh
uv run ruff format --check
uv run ruff check
uv run mypy src tests
uv run pytest
```

## Layout

- `src/learning_paths/core/`: the domain (skill graph, profile, gap analysis, path, progress). Plain Python, no web imports.
- `src/learning_paths/api/`: the FastAPI layer on top of the core.
