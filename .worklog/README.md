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
| Interface (API, CLI, UI, other) | REST API plus a web UI in Jinja + HTMX (D3) |
| Coding agent(s) and model(s) | Claude Agent SDK, Claude Opus 5.5 |
| LLM used in the agent feature | Claude and OpenAI behind one provider-agnostic layer (D7): generation, grading (Haiku), transcription |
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
- **Commits:** `5a7a0c8`, `2cc927d`, `90202c6`, `3f228d2`, `27184e6`
- **Looking back:**

### D4. Fixed syllabus order, depth compressed by what the learner already knows

- **When:** day 3 · **Area:** learning model
- **Context:** someone who already programs should not relearn what a loop is, but jumping straight to what is unique in the new stack (goroutines, panic/recover) leaves gaps in the basics.
- **Options considered:** reorder the path around what is new; skip known topics; keep the order and change the depth.
- **Choice:** every skill follows one canonical syllabus. Known transfer skills never reorder or skip a step; they compress it, from a full lesson down to "written the same as in X" or "like X, except this one difference".
- **Why:** the basics are always seen in the new syntax and idioms, and the path stays predictable. This is our take on the brief's "skip what you know" extension.
- **Agent's role:** I set the principle; the agent pointed out that skills.json stops at the skill level, so the syllabus inside a skill must be generated (D8).
- **Commits:** `cf00db7` (prompts and transfer marks)
- **Looking back:**

### D5. Micro-learning: cards and open exercises in short sessions

- **When:** day 3 · **Area:** learning model
- **Choice:** a skill is split into modules, a module into short concept cards with code, followed by open exercises ("explain what this code does", "find the bug"). The scheduling unit is a 20-minute session, so a missed day only shifts the dates.
- **Why:** open questions test understanding better than recognition, and they give the agent real work (D6). Short sessions are the brief's "survive a missed day" extension.
- **Agent's role:** I proposed the format; the agent proposed the 20-minute unit.
- **Commits:** `cf00db7`, `f4970b2`
- **Looking back:**

### D6. Answers by text or voice, graded by an LLM, with prepared options as fallback

- **When:** day 3 · **Area:** agent feature
- **Choice:** the learner answers by typing, by dictating in the browser, or by recording voice that the backend transcribes. The text goes to a fast model (Claude Haiku) that grades it and explains. If the learner asks for it, or grading is unavailable or fails, the backend returns pre-generated multiple-choice options instead, and the UI says why. A capabilities endpoint tells the UI what is available: without transcription the voice button is disabled.
- **Why:** the LLM does real work, and its failure is a designed path rather than an error page.
- **Agent's role:** the agent suggested text-only to save time; I kept voice. The capability flags came from the agent.
- **Commits:** `cf00db7`, `27184e6`
- **Looking back:**

### D7. One provider-agnostic AI layer

- **When:** day 3 · **Area:** architecture, agent feature
- **Choice:** the core defines what it needs from an AI (generate, grade, transcribe, batch) as interfaces; adapters for Claude and OpenAI implement them, chosen by which keys are configured. A larger model generates content, Haiku grades, OpenAI transcribes; all are configurable by environment variables.
- **Why:** the core and the UI never know which provider answered, either one can generate, and a missing key disables a capability instead of breaking the app.
- **Agent's role:** I set the abstraction; the agent proposed the model split.
- **Commits:** `cf00db7`
- **Looking back:**

### D8. Course generated on demand, first module live and the rest in batch

- **When:** day 3 · **Area:** agent feature, cost
- **Choice:** the content format is pinned as Pydantic models whose JSON schema drives structured output on both providers and validates the result. When a learner starts a course, the syllabus and module 1 are generated by direct calls; the remaining modules go to the providers' batch APIs at lower cost. If the learner reaches a module whose batch has not finished, it is generated directly.
- **Why:** the learner can start in seconds while the rest is built cheaply. Batch APIs only promise results within 24 hours, hence the direct fallback.
- **Agent's role:** I proposed batch generation; the agent added the direct fallback.
- **Commits:** `cf00db7`, `f4970b2`, `9c27425`
- **Looking back:**

### D9. Profile and goal: pick from the taxonomy, with the LLM as a shortcut

- **When:** day 3 · **Area:** domain
- **Choice:** the profile is a set of skills from skills.json, each with a level (none, basic, working, expert) and years of use; a pasted CV can be turned into proposed skills by the LLM, which the learner confirms. A goal (role, project or stack) is free text the LLM maps to target skill ids, with presets and the manual picker as fallback.
- **Why:** the taxonomy keeps everything comparable; the LLM only saves typing, and nothing depends on it.
- **Agent's role:** proposed by the agent, accepted by me.
- **Commits:** `f4970b2`, `27184e6`
- **Looking back:**

### D10. Deterministic gap analysis, progress and path changes in the core

- **When:** day 3 · **Area:** domain
- **Choice:** the gap is the target skills (plus their ancestors in the tree) minus what is known at a sufficient level. A known sibling skill marks a step as compressed (D4). Durations are estimated per card at generation; a weekly time budget gives an ETA. When the goal changes, completed work is kept, the gap is recomputed and the UI shows what was kept, added and dropped.
- **Why:** these are plain rules that can be tested without an LLM, so the core capabilities work with no keys at all.
- **Agent's role:** proposed by the agent, accepted by me.
- **Commits:** `f4970b2`
- **Looking back:**

### D11. Multi-user data model, generated courses owned by a user

- **When:** day 3 · **Area:** persistence
- **Choice:** profiles, courses and progress belong to a user in SQLite. Since generated content depends on each learner's profile, a course is stored per user for now; authentication is out of scope for the demo.
- **Why:** the service must serve arbitrary users. Sharing content across users (a shared base lesson plus per-transfer notes) is a later optimisation.
- **Agent's role:** the agent proposed a single local user; I required arbitrary users.
- **Commits:** `f4970b2`
- **Looking back:**

### D12. A pre-generated demo course ships with the repo

- **When:** day 3 · **Area:** delivery
- **Choice:** one generated course for a demo profile is committed, so the app runs end to end without any API key, and every AI failure path can be shown. Content is in English.
- **Why:** judges do not run the project with our keys, and the video cannot wait on a batch.
- **Agent's role:** proposed by the agent, accepted by me.
- **Commits:** `9c27425`
- **Looking back:**

### D13. Phone-first shell: three tabs, The Path as a constellation, one script for voice

- **When:** day 3 · **Area:** interface
- **Choice:** a bottom tab bar with The Path, Learn (bigger, in the centre) and Me. The Path draws the modules as stars climbing from the bottom; Me holds known skills, goal, pace, the catalogue and CV import as sub-screens. Voice recording needs the browser's MediaRecorder, so one small script of our own (`voice.js`) is the only exception to "no JavaScript" from D3.
- **Why:** the app is used on a phone in short sessions; Learn is the main action. Typing and the keyboard's own dictation always work, so voice is an addition, never a requirement.
- **Agent's role:** I set the tabs and the astronomy theme; the agent built the screens and proposed the voice script.
- **Commits:** `27184e6`
- **Looking back:**

### D14. Umbrella fields get no course of their own

- **When:** day 5 · **Area:** domain
- **Choice:** Mobile, DevOps, AI and Design are fields, not technologies. The gap drops one when another target falls under it; when it stays (alone, or as an ancestor), it gets a 1 to 2 module orientation that ends in "what to pick next". The goal assistant is told the same.
- **Why:** a live run turned "native iPhone apps" into iOS plus Mobile: two 8-module courses, six modules repeated.
- **Agent's role:** the agent found it in a live test; I chose this rule over shared modules across courses, which stays future work.
- **Commits:** `dd1d4ab`
- **Looking back:**

### D15. Models chosen by a side-by-side run

- **When:** day 5 · **Area:** AI
- **Choice:** Claude Opus 5.5 at low effort writes content; Haiku 5.5 grades, with explicit verdict rules; OpenAI defaults are GPT-6.1 Terra, GPT-6 Luna and gpt-transcribe.
- **Why:** on the same syllabus and module, Opus low was tighter than Sonnet at its default, about as cheap and faster; Terra was thin. Haiku called a right answer with a wrong reason "partial" until the rules said otherwise.
- **Agent's role:** the agent ran the comparisons; I picked the candidates (Opus low, the GPT-6 family).
- **Commits:** `0a2f967`
- **Looking back:**

### D16. Themes: design tokens, bundled looks, one AI theme per skill

- **When:** day 5 · **Area:** interface
- **Choice:** every colour, font and radius is a CSS custom property. A theme is a stylesheet loaded after the default (astronomy): Paper and Terminal are hand-made; "Match my skill" uses a stylesheet the AI designs for the skill being learned, stored once per skill and shared. The AI gets the tokens and class names and full CSS freedom, except loading anything external other than Google Fonts. Seven skill themes ship with the repo.
- **Why:** learning a new stack should feel like entering its world, and it shows the AI doing something beyond text.
- **Agent's role:** I set the idea (astronomy default, AI themes with free CSS first, then constrain if needed); the agent built it and checked contrast and screenshots of every theme.
- **Commits:** `2eded4d`
- **Looking back:** the AI themes were pretty but did not read as their skill; replaced by D17.

### D17. Themes are a fixed set; the AI no longer designs them

- **When:** day 6 · **Area:** interface
- **Choice:** drop "Match my skill" and theme generation. The seven AI drafts become plain bundled stylesheets with neutral names (Blueprint, Lagoon, Harbour, Cobalt, Lantern, Orbit, Midnight). Paper becomes Void ink on Vanilla with a Vitellary spark (colors.rac.so).
- **Why:** looking at them, none said "Python" or "Go"; a palette and a font cannot carry a technology. The feature cost an AI call per goal for decoration.
- **Agent's role:** I made the call after reviewing them and chose Paper's palette; the agent did the removal.
- **Commits:** `33d8628`
- **Looking back:**

### D18. The public preview has AI, under a daily cap

- **When:** day 6 · **Area:** AI
- **Choice:** the hosted preview runs with the project's own keys and `LP_DAILY_AI_CALLS` (100). The cap wraps every AI service and counts calls in memory per UTC day; past it, calls raise the same "unavailable" error, so every flow uses its usual fallback.
- **Why:** reviewers should see the AI working, and a public URL must not become an open tab on the keys.
- **Agent's role:** I asked for AI on the preview and pointed at the keys made for it; the agent proposed and built the cap.
- **Commits:** `74f5e00`
- **Looking back:**

### D19. Per-IP rate limits in two tiers

- **When:** day 6 · **Area:** security
- **Choice:** token buckets per client IP: every request draws from a general bucket (burst 20, 60 a minute); POSTs that reach a model also draw from a strict one (burst 3, 6 a minute). The client is the `X-Forwarded-For` entry written by the outermost proxy, counted from the right (`LP_PROXY_HOPS`; 4 on the preview). HTMX requests get a notice instead of a bare 429.
- **Why:** the daily cap (D18) bounds the bill but one client could spend it in a minute. Only the AI routes cost money, so they get the tight limit; per-endpoint limits would be more to tune for no gain.
- **Agent's role:** I asked for burst and per-minute limits and tightened the general tier; the agent proposed the two tiers and built them.
- **Commits:** `70d1679`
- **Looking back:**

### D20. The Path reads top to bottom, as a night sky

- **When:** day 6 · **Area:** interface
- **Choice:** modules run from the top; lines are straight, like a star chart, with labels beside the stars, away from their lines. In Astronomy the sky gets extra joined stars (branches and loops), twinkling background stars in white, blue and red, nebulae, and diffraction spikes on completed stars. All of it is seeded by the path, so it is the same sky on every visit; other themes hide it.
- **Why:** reading order on a phone is top to bottom, and Astronomy is the main look: the map should feel like the real sky, not a diagram.
- **Agent's role:** I described the sky (branches, cycles, colours, nebulae, brighter completed stars); the agent built the generator and the styles and tuned them on screenshots.
- **Commits:** `f252495`
- **Looking back:**

## Anything else

Optional: known limitations, shortcuts you took because of the five-day window, or what you'd build next.
