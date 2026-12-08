# Learning Paths

A service that takes a developer's current skills and a goal (a role, a project or a new stack) and returns a personal learning path they can work through step by step.

Built in **Python** for the Proxify "Go beyond your stack" challenge. The challenge brief is in [`docs/challenge/`](docs/challenge/), and the decisions behind the build are in [`.worklog/README.md`](.worklog/README.md).

## Stack

Python 3.13, uv, FastAPI, Pydantic v2, SQLModel on SQLite, Jinja + HTMX for the web UI, the Anthropic and OpenAI SDKs, pytest, ruff and mypy (strict).

## Run it locally

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run uvicorn learning_paths.main:app --reload
```

Open http://127.0.0.1:8000. The JSON API is under `/api`, with docs at http://127.0.0.1:8000/docs.

It works without any API key: an empty database gets a demo learner, Ada (TypeScript developer heading for FastAPI), with a bundled, pre-generated course. Every AI feature then shows its fallback.

## What the LLM does

- **Writes the course** for the learner's goal: the syllabus in a fixed order, then each module as cards and exercises, compressed where the learner already knows something similar. The first module is written live; the rest goes through the providers' batch APIs.
- **Grades open answers** ("explain this code", "find the bug"), typed or spoken. If grading is unavailable or fails, the learner gets prepared multiple-choice options and a message saying why.
- **Transcribes voice answers.**
- **Shortcuts in the profile:** turns a free-text goal into skills from the catalogue, and a pasted CV into proposed skills the learner confirms.

## Environment variables

All optional. Put them in the environment or in a `.env` file.

| Variable | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | | Enables Claude for generation and grading. |
| `OPENAI_API_KEY` | | Enables OpenAI for generation and grading, and voice transcription. |
| `LP_GENERATION_PROVIDER` | first key present | `anthropic` or `openai`. |
| `LP_GRADING_PROVIDER` | first key present | `anthropic` or `openai`. |
| `LP_ANTHROPIC_GENERATION_MODEL` | `claude-opus-5-5` | |
| `LP_ANTHROPIC_GENERATION_EFFORT` | `low` | `low` to `max`; empty for the model's default. |
| `LP_ANTHROPIC_GRADING_MODEL` | `claude-haiku-5-5` | |
| `LP_OPENAI_GENERATION_MODEL` | `gpt-6.1-terra` | |
| `LP_OPENAI_GRADING_MODEL` | `gpt-6-luna` | |
| `LP_OPENAI_TRANSCRIPTION_MODEL` | `gpt-transcribe` | |
| `LP_DISABLED` | `[]` | Capabilities to switch off on purpose, as JSON: `["grading", "transcription"]`. Useful to see the fallbacks. |
| `LP_DAILY_AI_CALLS` | | A cap on AI calls per UTC day, for a public instance. Past it, every AI feature falls back as if the provider were down. |
| `LP_RATE_LIMIT` | `true` | Per-IP rate limits. General tier: `LP_RATE_BURST` (20) and `LP_RATE_PER_MINUTE` (60); routes that call a model: `LP_AI_RATE_BURST` (3) and `LP_AI_RATE_PER_MINUTE` (6). |
| `LP_PROXY_HOPS` | `0` | Proxies in front of the app, to find the client in `X-Forwarded-For`. `0` uses the connecting address. |
| `LP_DATABASE_URL` | `sqlite:///learning_paths.db` | |

## Regenerating the demo course

```sh
uv run python -m learning_paths.demo start     # syllabus and first module live, the rest in batch
uv run python -m learning_paths.demo collect   # repeat until nothing is pending (--fill writes the rest directly)
uv run python -m learning_paths.demo export    # writes src/learning_paths/data/demo/
```

## Checks

```sh
uv run ruff format --check
uv run ruff check
uv run mypy src tests
uv run pytest
```

## Layout

- `src/learning_paths/core/`: the domain (skill graph, profile, gap analysis, progress, content schema, prompts) and the AI protocols. Plain Python, no web or provider imports.
- `src/learning_paths/ai/`: the Claude and OpenAI adapters behind those protocols.
- `src/learning_paths/store.py`: persistence on SQLite.
- `src/learning_paths/learning.py`: the application service that the interfaces call.
- `src/learning_paths/api/`, `src/learning_paths/web/`: the JSON API and the web UI.
