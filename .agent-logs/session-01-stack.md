# Session 1: defining the stack

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: Let's get ready to work in a coding challenge. Context incoming.

**Agent:**

Ready when you are. Send the context and I'll take a look.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: [document: <host-path>  filename: "proxify.mhtml"]

> tool call `ToolSearch`: `{"query": "select:mcp__tools__media_to_box,mcp__tools__sandbox_bash,mcp__tools__sandbox_read", "max_results": 3}`

> result: 

> tool call `media_to_box`: `{"path": "<host-path>", "dest": "/work/proxify/proxify.mhtml"}`

> result: {   "path": "/work/proxify/proxify.mhtml",   "bytes": 107196,   "project": "<project>",   "box": "<project>" }

> tool call `sandbox_bash`: `{"cmd": "cd /work/proxify && python3 -I - <<'EOF'\nimport email, html, re\nfrom email import policy\nm = email.message_from_bytes(open('proxify.mhtml','rb').read(), policy=policy.default)\nfor p in m.walk():\n    ct = p.get_content_type()\n    print(\"PART\", ct, p.get('Content-Location'))\n    if c`

> result: {   "project": "<project>",   "exit_code": 0,   "stdout": "PART multipart/related None\nPART text/html https://<chat-url>\nPART text/css https://<chat-url>\nPART text/css cid:<email>\nPART text/css cid:<email>\nPART text/css cid:<email>\n420 proxify.txt\n",   "stderr": "" }

> tool call `sandbox_read`: `{"paths": ["/work/proxify/proxify.txt"]}`

> result: {   "path": "/work/proxify/proxify.txt",   "bytes": 420,   "content": "\r\n\n    Echo\r\n\n    arrow_backP\n proxify-stack-challenge �� 2 group\ngroupmore_vert ��scar \n 2026.12.6 - 4:46 PM \nLet's get ready to work in a coding challenge. Context incoming.\n\n���\n\n ��ndigo \n 2026.12.6 - 4:46 PM \…

**Agent:**

The file you sent is a saved copy of this chat itself (your message and my reply), so there's no challenge context in it. Reading the repo now.

> tool call `sandbox_bash`: `{"cmd": "cd /work && rm -rf proxify && git clone -q https://github.com/proxify-hackathons/go-beyond-your-stack-starter && cd go-beyond-your-stack-starter && git log --oneline | head -5 && find . -path ./.git -prune -o -type f -print | head -100"}`

> result: {   "project": "<project>",   "exit_code": 0,   "stdout": "e7d4a6e README: scoring, what you need, rules and checklist rows (#4)\n4f340eb Update README.md with worklog\nc0764a8 Delete DECISION_LOG.md\nc9fb29a Create README.md for worklog\na2e1933 Merge pull request #3 from proxify-hackathons/kit-syn…

> tool call `sandbox_read`: `{"paths": ["/work/go-beyond-your-stack-starter/README.md", "/work/go-beyond-your-stack-starter/STACK_TIERS.md", "/work/go-beyond-your-stack-starter/.worklog/README.md", "/work/go-beyond-your-stack-starter/skills.json"]}`

> result: {   "files": [     {       "path": "/work/go-beyond-your-stack-starter/README.md",       "ok": true,       "content": "# Go beyond your stack  \n\n**Build learning paths in an unfamiliar stack**\n\nThis repo contains the info to get you started with this challenge and submit your solution.\n\nQuesti…

**Agent:**

I've read the repo. The `proxify.mhtml` you sent first turned out to be a saved copy of this chat, so it added nothing.

**The challenge:** build a learning-path service in a stack that's new to you, solo. It needs five features working: a skill profile with a goal, gap analysis against `skills.json` (a tree of 100 skills), a learning path, progress tracking that handles changes to the path, and an LLM feature that still behaves sensibly when the call fails.

**Deliverables:** your own public repo, a README, a video of up to 3 minutes, and a decision log. Every decision (D1, D2…) must be logged when you make it and tagged in commits with `Decision: Dn`. They also want the agent config and session logs. No squashing or force-pushing.

**Deadline:** Wed 9 Dec, 09:00 CET. That's about 2.5 days, for a challenge built for five. Your first commit can only come after kick-off.

Which distance and stacks does your dashboard show? If your home stack is TypeScript, Rust and Elixir are "far" and Go, Kotlin and Java are "medium".

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
[Note: contains transcribed voice note(s) — may have errors, infer from context]
Óscar: [voice note: "No, algo está mal con el primero porque eso no es una copia del chat. No entiendo qué pasó ahí, pero de pronto no te abrió y te confundiste o algo, pero el archivo no es una copia del chat. Tratemos de entender qué sucede."]

**Agent:**

Checking the raw file.

> tool call `sandbox_bash`: `{"cmd": "cd /work/proxify 2>/dev/null || { mkdir -p /work/proxify; }; ls -la /work/proxify /work/incoming 2>&1; "}`

> result: {   "project": "<project>",   "exit_code": 2,   "stdout": "ls: cannot access '/work/incoming': No such file or directory\n/work/proxify:\ntotal 8\ndrwxr-xr-x 2 box box 4096 Dec  6 21:49 .\ndrwxr-xr-x 1 box box 4096 Dec  6 21:49 ..\n",   "stderr": "" }

> tool call `media_to_box`: `{"path": "<host-path>", "dest": "/work/proxify/proxify.mhtml"}`

> result: {   "path": "/work/proxify/proxify.mhtml",   "bytes": 107196,   "project": "<project>",   "box": "<project>" }

> tool call `sandbox_bash`: `{"cmd": "cd /work/proxify && head -c 800 proxify.mhtml; echo; echo ----; grep -n -i \"Snapshot-Content-Location\\|^Subject\\|^Date\\|Content-Location\" proxify.mhtml | head; sha256sum proxify.mhtml"}`

> result: {   "project": "<project>",   "exit_code": 0,   "stdout": "From: <Saved by Blink>\r\nSnapshot-Content-Location: https://<chat-url>\r\nSubject: Echo\r\nDate: Sun, 06 Dec 2026 21:47:44 GMT\r\nMIME-Version: 1.0\r\nContent-Type: multipart/related;\r\n\ttype=\"text/html\";\r\n\tboundary=\"----MultipartBo…

**Agent:**

The file on disk really is a saved copy of this chat, and the bot didn't produce it: Chrome did. Its own headers show it.

- **Created by:** "Saved by Blink" (Chrome's Save page as…, MHTML format).
- **Page saved:** `<chat-url>…`, which is this Echo conversation.
- **Saved at:** 21:47:44 UTC (4:47 PM your time), one minute after my "Ready when you are".

The only thing that names Proxify is the filename, `proxify.mhtml`, which you typed. My guess is that Save ran on the Echo tab instead of the Proxify one. The only HTML part is that chat page, so there's nothing else in the file to recover.

If you save it again from the Proxify tab, check that the address in the save dialog isn't <chat-url>. A PDF also works: Print → Save as PDF.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: OK. Trying something dirtier but safer: here's the page readable text.

---

Go beyond your stack
Build a service that takes a developer's current skills and a goal, such as a role, a project or a new stack, and returns a personal learning path they can work through step by step. You build it with coding agents, in a stack outside your own, in five days.

Submissions close in 2 days 10 hours

Challenge momentum

331 registered for this challenge

This is your challenge

Continue my submission
Registration closed on 3 Dec 2026 at 22:00 CET. Your answers are locked.

Timeline
Registration opens(done)

30 Nov 2026 · 12:00 CET

Registration closes(done)

3 Dec 2026 · 22:00 CET

Kick-off(done)

4 Dec 2026 · 09:00 CET

Submission deadline(next)

9 Dec 2026 · 09:00 CET · in 2 days 10 hours

Results published

14 Dec 2026 · 12:00 CET

About this challenge
What you'll build
Learning paths, built in a stack that's new to you. A few places you could start.

A tool that tells you what to skip, because you already know it from another language.
An agent that argues with you about the order of the steps.
A path that fits into the 20 minutes before standup and still works after a day you missed.
Rules
Solo only.
Coding agents are required. Use your own tools and subscriptions; a paid plan isn't required.
When you apply, pick your home stack from the list. After applications close, we assign how far you move from it: close, medium, or far.
At kick-off you get your distance and choose a stack within it. Tell us the stack you built in when you submit.
Start after kick-off. You get the full brief and starter kit at kick-off. There’s nothing to prepare before then.
Public templates, generators, and libraries are fine. Code you wrote before kick-off isn't, unless it's a public plugin or skill you wrote that other people already use.
The full brief and submission questions open at kick-off.
Starter kit
Everything you need to build and submit is in the starter kit: the full spec, the skill graph, the work log template, and the stack tiers table. Open the starter kit.

Your distance and the stacks you can build in are on your dashboard.

Core capabilities
Which steps would you take to succeed in a new role, project or stack? Now you can build a solution for it with these five core capabilities.

Skill profile: their current skills, experience and goal.
Gap analysis: the skills they're missing for that goal.
Learning path: the steps to get there, and how long they'll take.
Progress check: what's done and what's next.
Agent feature: an LLM doing real work in your service.
Extensions
Done with the five core capabilities? Go further with features of your own, and show each one in your video. Extensions don't add points, but if two shortlisted entries are tied, the one with more extensions wins.

How it's scored
Judges score every entry the same way. Your video must show the five core capabilities working. Then we score how idiomatic your code is in the stack you built in, and how well your agent feature works, including when an LLM call fails.

What you'll submit
Your code, the stack you built in, a demo video of up to 3 minutes, a work log, and your agent configuration. The full checklist comes with the spec.

**Agent:**

That fills in the gaps. Here's what it adds to the starter repo:

- **Kick-off was 4 Dec**, so you can commit now. The time lost is real: the 5-day budget is down to about 2.5.
- **The learning path needs durations** ("how long they'll take"). The repo's README doesn't mention that.
- **Their own ideas favour transfer:** skip what you already know from another language, an agent that argues about step order, and paths that survive a missed day. All three make good extensions.
- **Scoring:** how idiomatic the code is in the new stack, and how the agent feature behaves when the LLM call fails. That second point decides the design.

One thing is still missing: your distance and stack options, from the dashboard.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: I picked Typescript as my home. Got "Close", and picked Python.

**Agent:**

Python, then. Here's a stack proposal for you to accept or change:

- **Tooling:** `uv`, `ruff` and `mypy --strict`, so the code reads as idiomatic Python to the judges.
- **Service:** FastAPI with Pydantic v2 models, SQLite through SQLModel (or plain SQLAlchemy 2.0), and `pytest`.
- **Interface:** the FastAPI API, plus a small Jinja + HTMX UI so the video looks good. A Typer CLI is the cheaper alternative.
- **LLM fallback:** without the LLM, the service still answers from the graph and fixed rules; the LLM only adds to that. Calls get timeouts, retries and schema validation, and a failed call gets a visible "degraded" label.

Before I start: which GitHub repo (new and public, under your account), and which LLM do you want for the agent feature?

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: Briefly explain each of those tools.

**Agent:**

Here's what each one does, with the closest TypeScript equivalent in brackets:

- **uv:** installs Python and packages, and handles virtualenvs and lockfiles. Very fast. (npm + nvm)
- **ruff:** linter and formatter in a single tool. (ESLint + Prettier)
- **mypy:** type checker for Python's type hints; `--strict` rejects anything untyped. (tsc)
- **FastAPI:** web framework. Routes are typed functions, and it validates input and writes OpenAPI docs from those types. (Express, but closer to Nest)
- **Pydantic v2:** data models with runtime validation and parsing. FastAPI relies on it. (Zod)
- **SQLite:** a database stored in one file, with no server. Same as in Node.
- **SQLModel / SQLAlchemy 2.0:** ORM. SQLAlchemy is the standard; SQLModel is a thin layer over it that lets one class serve as both table and Pydantic model. (Prisma / TypeORM)
- **pytest:** test runner, with plain `assert`s and fixtures. (Jest / Vitest)
- **Jinja:** server-side HTML templates. (EJS / Handlebars)
- **HTMX:** HTML attributes that swap in fragments from the server, so you get an interactive UI without writing JS.
- **Typer:** builds a CLI from typed functions. (Commander)

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: FastAPI is Python, right? I guess that ORM too? What about those Jinja and HTMX things? And Typer?

**Agent:**

Yes. FastAPI, SQLModel/SQLAlchemy, Jinja and Typer are all Python libraries, installed with `uv add` and used from Python code.

HTMX is the one exception. It's a small JavaScript library, but you load it with a `<script>` tag and never write any JS: you only add attributes like `hx-post` to the HTML your Jinja templates render, and the logic stays in Python on the server. It fits the rule well and makes Python carry everything.

If you want zero JS in the repo, plain HTML forms with full page reloads also work. They're just less smooth in the video.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: Your stack sounds good. Talking about the frontend, any other Python-centric tools for it that could be cool to use? I don't know, other things that convert Python to JS or similar stuff.

**Agent:**

Yes, there are several:

- **NiceGUI:** UI written in Python that renders Vue/Quasar components in the browser. It runs on FastAPI, so it can be mounted on the same app. Good-looking, and the best fit for this project.
- **Reflex:** Python compiled to a React/Next.js app. Powerful, but heavier, with its own state model and a Node build step underneath.
- **FastHTML:** HTML components written as Python functions, with HTMX built in. Lean, and still young.
- **Streamlit / Gradio:** dashboards in a few lines. Very fast to build, but the rerun model doesn't suit a service with progress tracking, and it reads like a demo rather than an app.
- **PyScript / Brython:** real Python running in the browser (via WebAssembly or transpiled to JS). Slow to load and fiddly to debug; neat, but risky with 2.5 days left.
- **Textual:** a TUI in the terminal, if you'd rather go CLI-first. It looks great on video.

My vote: **NiceGUI**. One process with FastAPI, everything in Python, and it holds up in the video. HTMX + Jinja remains the safer, more conservative choice.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: The app doesn't need to be web, right?

**Agent:**

Right. The README says: "Any interface works: API, command line or UI." The only requirement is that the video shows all five capabilities running.

A CLI or TUI (Typer, or Textual) is completely valid. Textual in particular can look very good on screen, and it saves you the HTTP layer if you don't want an API.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: I don't need to deliver the app running, right? Remind me the deliverables

**Agent:**

Right, nothing has to be deployed. The README only needs to explain how to run it locally. The deliverables:

1. **Public repo** with your code.
2. **README** naming the stack and explaining how to run it locally.
3. **Stack**, entered in the form (Python).
4. **Video** of up to 3 minutes, screen recording only, showing all five capabilities running.
5. **Decision log** in `.worklog/README.md`, under 200 lines, with D1, D2… tagged in commits.
6. **Agent files:** config such as AGENTS.md or `.claude`, plus session logs with paths, emails and IDs removed.
7. **Git history** left as it is: no squash, rebase or force-push.

Deadline: Wed 9 Dec, 09:00 CET.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: What is skills.json

**Agent:**

`skills.json` is the skill graph: about 100 skills from Proxify's taxonomy, in simplified form. Each entry is `{id, name, parent_id}`, and `parent_id` makes it a forest of trees. For example, SQL → PostgreSQL, Python → FastAPI, DevOps → Kubernetes.

It only contains that hierarchy. There are no levels, prerequisites, durations or role definitions. So "what does a Backend Python role need" and "what comes before what" are ours to define, either as our own data or generated by the LLM on top of the graph. That's where the interesting design work is.

It also has odd placements: Kotlin under Android, Jest and JSON under JavaScript, Selenium as a root. The code shouldn't assume the tree makes sense.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
Óscar: Why do you think Kotlin under Android is odd?

**Agent:**

Because Kotlin is a general-purpose language and Android is a platform. Kotlin is also used for backend (Spring, Ktor) and multiplatform, and the graph puts the other languages, like Java, Python and Go, at the root. So by the graph's own logic, Kotlin should be a root next to them.

It is defensible, though: in a hiring marketplace most Kotlin demand is Android, so the taxonomy reflects the market rather than the language. "Odd" was too strong; "pragmatic" is fairer. The design point still holds: the graph should be treated as data, not as a correct ontology.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
[Note: contains transcribed voice note(s) — may have errors, infer from context]
Óscar: [voice note: "Sí, yo creo que me interesaba entenderlo porque yo creo que es que ese grafo se basa mucho en las necesidades de mercado. Al fin y al cabo, Proxify ofrece desarrolladores para proyectos reales. y si te soy muy sincero, yo jamás he visto que se busque a alguien que sepa Kotlin para cosas que no sean Android. Sí, seguramente se puede, pero así como también se podría crear una aplicación de, no sé, corporativa de escritorio utilizando JavaScript, pero es más tan común, ¿no?"]

**Agent:**

Agreed. The graph reflects what clients hire for, not what each language could do in theory, and for a talent marketplace that's the right criterion.

That's useful for the design: if the graph is market-driven, the learning path can be too. Prioritize skills by what roles actually ask for, and treat the parent relationship as "usually shows up together on the job", not as "is a subtype of". That gives the gap analysis a sound argument for the order of the steps.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
[Note: contains transcribed voice note(s) — may have errors, infer from context]
Óscar: [voice note: "Recuérdame brevemente las cinco capacidades que tengo que cumplir."]

**Agent:**

1. **Skill profile:** the user's skills, levels, experience and goal (a role, a project or a new stack).
2. **Gap analysis:** the missing skills for that goal, starting from the graph. Skills can be added or removed.
3. **Learning path:** the steps to cover the gap, and how long they'll take.
4. **Progress check:** what's done, what's next, and what happens if the path changes.
5. **Agent feature:** an LLM doing real work, which degrades gracefully when the call fails.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
[Note: contains transcribed voice note(s) — may have errors, infer from context]
Óscar: [voice note: "Yo quiero analizar un poquito más este grafo, entonces por favor súbelo a Thunderclit. Lo puedes subir como JSON directamente para obtener el árbol navegable. En particular quiero entender cuáles son las raíces de ese grafo."]

> tool call `ToolSearch`: `{"query": "select:mcp__tools__curl_auth,mcp__tools__curl_auth_docs", "max_results": 2}`

> result: 

> tool call `curl_auth_docs`: `{"api": "thunderclip"}`

> result: # thunderclip  Base URL (variant `root`, called as `thunderclip.root`): https://thunderclip.com  The call is brokered by Warden, which attaches the credential itself (grant chosen from the URL). Never set an Authorization header; it is refused. The two are separate: this registry says which URLs `cu…

> tool call `sandbox_bash`: `{"cmd": "cd /work/go-beyond-your-stack-starter && python3 -I -c \"\nimport json\nd=json.load(open('skills.json'));ids={s['id'] for s in d}\nprint(len(d))\nroots=[s for s in d if s['parent_id'] is None]; orph=[s for s in d if s['parent_id'] is not None and s['parent_id'] not in ids]\nprint(len(roots)`

> result: {   "project": "<project>",   "exit_code": 0,   "stdout": "100\n40 ['SQL', 'JavaScript', 'Python', 'AWS', 'DevOps', 'Docker', 'Git', 'NoSQL', 'Java', 'PHP', 'CSS', '.NET', 'Redis', 'QA', 'Project Management', 'Design', 'HTML', 'Linux', 'Mobile', 'GitHub Actions', 'AI', 'Data Analytics', 'GraphQL', '…

> tool call `sandbox_bash`: `{"cmd": "cd /work/go-beyond-your-stack-starter && python3 -I -c \"\nimport json\nd=json.load(open('skills.json'))\nkids={}\nfor s in d: kids.setdefault(s['parent_id'],[]).append(s)\ndef node(s):\n    n={'id':s['id'],'name':s['name']}\n    c=sorted(kids.get(s['id'],[]),key=lambda x:x['name'].lower())`

> result: {   "project": "<project>",   "exit_code": 0,   "stdout": "3\n20\n[('DevOps', 9), ('JavaScript', 9), ('Python', 6), ('SQL', 5), ('Project Management', 3), ('.NET', 2), ('AI', 2), ('AWS', 2), ('CSS', 2), ('PHP', 2), ('QA', 2), ('Android', 1), ('API', 1), ('Dart', 1), ('Data Analytics', 1), ('Design',…

> tool call `curl_auth`: `{"url": "https://thunderclip.com/api/?ext=json&filename=skills-tree.json", "method": "POST", "body_file": "/work/skills-tree.json"}`

> result: HTTP 201 content-type: application/json; charset=utf-8  {"id":"<id>","url":"<clip-url>","contentType":"application/json","extension":"json","filename":"skills-tree.json","size":3145,"createdAt":"2026-12-06T22:09:11.331Z","disableAt":"2026-12-07T22:09:11.331Z"}

**Agent:**

Here's the tree: <clip-url> (it expires in 24 hours)

I didn't upload `skills.json` as it is, because it's a flat list. I rebuilt it as a nested tree, with roots sorted by number of children.

**Roots: 40 of 100 skills.**
- **20 roots have children.** The biggest are DevOps (9), JavaScript (9), Python (6), SQL (5) and Project Management (3).
- **The other 20 are roots with no children:** Docker, Git, Redis, HTML, Linux, GitHub Actions, GraphQL, Microservices, C++, Machine Learning, Selenium, Claude Code, Golang, iOS, Vite, JWT, Prompt Engineering, RAG, GitHub Copilot, Data Engineering.

The tree is at most 3 levels deep (e.g. JavaScript → TypeScript → Angular). Every `parent_id` points to an existing skill.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
[Note: contains transcribed voice note(s) — may have errors, infer from context]
Óscar: [voice note: "¿tú cómo interpretas el requisito que tiene de que tiene que funcionar los 20 minutos antes de una stand-up y funcionar al día siguiente, algo así? Yo no entiendo esa frase bien."]

**Agent:**

It's not a requirement. It's one of three example ideas under "A few places you could start", so it's optional inspiration.

How I read it:
- **"Fits into the 20 minutes before standup":** the path is cut into small steps, each doable in about 20 minutes, instead of "learn Kubernetes (2 weeks)". That suits a developer who's already working full-time.
- **"Still works after a day you missed":** the plan isn't tied rigidly to a calendar. If you skip a day, it reschedules and tells you what's next, without breaking and without piling up overdue tasks.

It connects to core capability 4, "what happens if the path changes". It would make a natural extension.

**Human:**

[Echo group "proxify-stack-challenge" <conv>]
[Note: contains transcribed voice note(s) — may have errors, infer from context]
Óscar: [voice note: "Bueno, estoy pensando lo siguiente, estoy pensando que va a ser mejor crear una herramienta web. La razón es la siguiente, si bien una herramienta de consola suena atractiva porque no tendríamos que trabajar en backend y tantos elementos ni lidiar con temas de red y demás, un aplicativo web probablemente va a ser más atractivo, nos va a permitir tener efectos más bonitos y generar hacer una aplicación más llamativa en general y pues en términos generales, también creo que nos permitiría obtener un resultado más comercializable en el futuro. y lo digo por mí mismo. Este proyecto uno se queda con los derechos, proxyfile, lo digo con claridad. Entonces, incluso podría ser un proyecto bonito para después publicar o algo. Ahora bien, estoy pensando, el frontend evidentemente, pues puede ser hecho en diferentes plataformas. Entonces lo que se me ocurre es que podríamos hacer el backend en Python y para el frontend podemos intentar primero hacer el frontend web utilizando las herramientas que ya vimos que nos permitirían quizás desarrollar todo en Python, ¿sí? Pero si vemos que eso nos fuerza a alejarnos demasiado de Python, entonces podríamos considerar la posibilidad de volver a la consola hecha en Python y que se comunica con el backend hecho en Python, ¿sí? O sea, tendríamos la consola como un plan B en caso de que el plan A no produzca los resultados lo suficientemente buenos. ¿Qué te parece?"]

**Agent:**

I like it, with three adjustments:

1. **Build the core as a pure Python package:** profile, gap, path and progress, with no web dependencies. FastAPI only exposes it. That way plan B costs a Typer/Textual layer and not a rewrite, and it's also what reads as idiomatic Python.
2. **Timebox plan A:** a NiceGUI spike of about 3 hours on screens that matter (profile + path). If it looks bad or fights us, we switch then, not on Tuesday night.
3. **Commercially:** with a clean REST API, a future product can swap in a TS frontend without touching the backend.

This is your D1 and D2 for the worklog. Should I write them up?
