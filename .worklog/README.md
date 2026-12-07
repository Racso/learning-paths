# Work log

Record the decisions that shaped your solution, and why you made them. Pick real choices you had to weigh, not every small step. Judges and reviewers read this alongside your code, demo and agent files.

Keep it short: a few lines per field is enough. Don't put your name or other personal details in this file.

## Linking decisions to your git history

Every decision must be traceable in your commits. Follow these three rules:

1. **Give each decision an ID**: `D1`, `D2`, `D3`, and so on, in the order you make them.
2. **Log it when you make it.** Add the entry to this file in the same commit as the first code that carries the decision out, or in an earlier commit. Don't write the log at the end.
3. **Tag every commit that carries the decision out** with a trailer on the last line of the commit message:

   ```
   Add retry wrapper for outbound HTTP calls

   Decision: D4
   ```

   A commit that carries out more than one decision gets one trailer line per decision.

Don't squash, rebase or force-push your history, because that removes the link between this log and your code.

Check your links before you submit:

```
git log --grep="Decision: D4" --oneline
git log --oneline -- .worklog/README.md
```

The first command should list the commits for that decision. The second should show this file growing over the five days, not appearing in one commit at the end.

## About your build

| | |
|---|---|
| Stack you built in | Python (FastAPI, Pydantic v2, SQLModel on SQLite) |
| Interface (API, CLI, UI, other) | REST API plus a web UI (NiceGUI or Jinja + HTMX, see D3); CLI as fallback |
| Coding agent(s) and model(s) | Claude Agent SDK, Claude Opus 5.5 |
| LLM used in the agent feature | To be decided |
| Extensions built, if any | |

## Decisions

### D1. Python stack and tooling

- **When:** day 3
- **Area:** tooling, architecture
- **Context:** home stack is TypeScript; the assigned distance is "close", and Python was chosen from it. Code is scored on how idiomatic it is in Python, and about two and a half days remained after kick-off.
- **Options considered:** FastAPI or Django or Flask for the service; SQLModel or plain SQLAlchemy 2.0 or raw SQL for persistence; uv or Poetry or pip for packaging.
- **Choice:** uv, ruff, mypy in strict mode, FastAPI, Pydantic v2, SQLModel on SQLite, pytest.
- **Why:** this is the current mainstream for a typed Python service, so the result reads as idiomatic. Type hints plus mypy strict keep the habits from TypeScript useful instead of fighting them. SQLite needs no server, so the project runs locally with one command. Trade-off: SQLModel is a thin layer over SQLAlchemy and less mature; we drop to SQLAlchemy where it gets in the way.
- **Agent's role:** the agent proposed the stack and explained each tool by its TypeScript equivalent; I checked that every piece is Python and accepted it.
- **Commits:** `33c470c`
- **Looking back:**

### D2. Core logic independent of HTTP

- **When:** day 3
- **Area:** architecture
- **Context:** the service needs an API, a web UI and possibly a CLI, and the domain (skill profile, gap analysis, learning path, progress) must stay the same across all of them.
- **Options considered:** logic inside the FastAPI route handlers; a pure Python core package with the API as a thin layer on top.
- **Choice:** a `core` package with the domain models and logic and no web imports; the FastAPI layer only validates, calls the core and serialises.
- **Why:** the core can be tested without HTTP, the routes stay thin, and the interface can change without touching the logic. Trade-off: a little more structure than a hackathon strictly needs.
- **Agent's role:** the agent raised the separation; I confirmed it as a requirement rather than an option.
- **Commits:** `33c470c`
- **Looking back:**

### D3. Web UI in Python, with a CLI as plan B

- **When:** day 3
- **Area:** interface
- **Context:** any interface is accepted. A CLI is cheaper to build; a web UI shows better in a three-minute video and makes the project easier to grow into a product later. The organisers confirmed that only the core capabilities must be in the assigned stack, so a UI in another technology would be allowed; staying in Python on the front end as well is our own choice, to keep the whole entry in one stack.
- **Options considered:** CLI (Typer or Textual); NiceGUI; Jinja templates with HTMX; Reflex; Streamlit or Gradio; Python in the browser (PyScript, Brython).
- **Choice:** a web UI that talks to the running backend over HTTP. Spike NiceGUI and Jinja + HTMX on the same screens (profile and learning path), keep the better one, and fall back to a Python CLI talking to the same API if neither gives a good enough result. **Outcome:** both were built on mock data with one shared theme; Jinja + HTMX won and NiceGUI was removed.
- **Why:** both candidates keep all the code in Python: NiceGUI writes the UI in Python, and HTMX only adds HTML attributes, with no JavaScript of our own. Reflex adds a Node build and its own state model; Streamlit and Gradio do not fit a stateful service; in-browser Python is too slow and risky for the time left. The spike is time-boxed so a bad result costs hours, not the deadline. In the spike, HTMX covered the whole interaction with three attributes and no JavaScript, and the CSS transitions survived the swaps; NiceGUI also worked but needed Quasar style overrides, a workaround for inline elements, and its refreshes restarted the CSS animations.
- **Agent's role:** the agent listed the Python-centric UI options with their trade-offs and recommended NiceGUI; I chose to try HTMX as well and set the CLI fallback.
- **Commits:** `5a7a0c8`, `2cc927d`, `90202c6`
- **Looking back:**

## Anything else

Optional: known limitations, shortcuts you took because of the five-day window, or what you'd build next.
