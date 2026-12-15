# ECHO – Personal assistant in the terminal

> The project's context file. It's for picking up the work at any moment and so the AI that helps me code (Claude in VS Code) knows what we're doing, what we've decided and where we are.

---

## 1. Goal

Build **Echo**, a personal assistant for my computer that lives in the terminal, inspired by Iron Man's Jarvis:

- I write to it in **Spanish or English**, it understands what I want, decides what to do and does it (open programs, search the internet, control the music, tell me the weather, manage reminders, calendar and notes...).
- It answers in writing in a **polished, pleasant console**: colours, tables, markdown, its own `/` commands and Tab completion.
- Being text, it can do more than a voice assistant: work with files, paste long texts, show tables and search my documents (RAG).
- It's a **personal project, to learn and for my own use**, not to sell.

> **Change of course (October 2026):** at first Echo was going to be voice-based ("Hey Echo"). After trying voice (Whisper + Piper) I decided to stay with text: it's faster, more reliable and allows more features. The voice work is kept in the `archivo/voz` branch, unmerged.

### Key requirements

- **100 % free.** No paid APIs or new subscriptions.
- **Local and private** whenever possible: my data doesn't leave the computer (except what needs it: web searches, the weather and Spotify).
- **In phases:** have something working soon and keep extending it.
- **Safe:** it never does dangerous actions (delete files, run system commands, send messages) without asking me for confirmation.
- **Under my control:** Ctrl+C stops an answer; `/exit` or "shut down" close it. Closed, it uses nothing.
- **Nice and comfortable to use:** the console is part of the project, not a detail.
- **Private in git too:** my personal data stays local only. Nothing personal or compromising is ever committed.
- **Well documented and versioned:** README always up to date and clean commits with Conventional Commits.
- **Universal:** the code, the documentation and the commits are in English. Spanish is only what the user sees when Echo is in Spanish (and the Spanish copies of the docs).

---

## 2. Technical decisions (stack)

| Piece | Chosen tool | Why |
|---|---|---|
| Language | **Python 3.11+** | All the AI libraries are in Python. |
| Brain (LLM) | **Ollama** + **Qwen3** model (`qwen3:8b`, or `qwen3:4b` if the computer is short) | Free, local, good Spanish and English and supports *tool calling* (the model can use tools). |
| Console (Phase 3) | **rich** + **prompt_toolkit** | `rich` paints colours, panels, tables and markdown; `prompt_toolkit` gives the input line with completion (Tab), history (↑/↓) and a bottom bar. Free and they work well on Windows. |
| Web searches | **ddgs** (DuckDuckGo) | Free and without an API key. |
| Spotify | **spotipy** + **python-dotenv** (official API, PKCE) | Free with my Premium; Client ID in `.env`, permission in `data/`. |
| Weather | **Open-Meteo** | Free and without an API key. |
| Currency exchange | **Frankfurter** (European Central Bank rates) | Free and without an API key; only the currency codes are sent. |
| System info | **psutil** | CPU, RAM, battery, etc. |
| Music and volume | **winrt** (Windows media panel) + media keys | Controls any player without an API. |
| Reading files | **pypdf** (PDF) + **python-docx** (Word) | Free and local. Added in Phase 4 to read files. |
| Documents (RAG, Phase 5) | **Ollama** embeddings (`qwen3-embedding:0.6b`) + **SQLite** | Free, local and with no extra servers. No `numpy`: with a few hundred fragments, plain Python compares in milliseconds. |
| Configuration | **config.yaml** + **config.local.yaml** | `config.yaml` (committed) has the defaults without personal data; `config.local.yaml` (not committed) has my data: city, name, preferences. |
| Secrets | **.env** (not committed) + **.env.example** (committed, empty) | Keys like Spotify's or the Google Calendar script's. |
| Google Calendar (optional) | **Google Apps Script** (`extras/google_calendar.gs`) + `urllib` | Free, no card, no Google Cloud and no libraries; the permission doesn't expire (with OAuth in testing mode it expired every 7 days). |
| Languages (Phase 7) | `echo/language.py` + `echo/texts/` | Own `t("key")`, no libraries: two dictionaries with the same keys. |
| Version control | **git** + **pre-commit** | Checks every commit before creating it: secrets, large files, code format and message format. |
| Code quality | **ruff** | Fast and free Python linter and formatter. |

### Who does what with Claude

- **Claude (my subscription)** = the **programmer** that helps me build Echo from VS Code. Note: the Claude subscription doesn't include the API, so Claude can't be Echo's brain for free.
- **Qwen3 in Ollama** = Echo's **brain** when it's running. Free and unlimited.

### Rough hardware requirements

- `qwen3:4b`: about 8 GB of RAM. Works on almost any modern computer.
- `qwen3:8b`: about 16 GB of RAM, or a graphics card with 8 GB or more. Quite a bit smarter.
- With an NVIDIA graphics card the model answers much faster.

---

## 3. Architecture

```
 [Keyboard]
     │
     ▼
 ┌─────────────────────┐   /command   ┌──────────────────┐
 │ Console             │ ───────────▶ │ Own commands     │  direct code, without
 │ prompt_toolkit+rich │              │ /calendar /notes │  going through the model
 └─────────┬───────────┘              └──────────────────┘
           │ normal text
           ▼
 ┌─────────────────────┐      calls tools        ┌──────────────┐
 │ Brain (LLM)         │ ◀──────────────────────▶ │ Tools        │
 │ Ollama / Qwen3      │                          │ (tools/)     │
 └─────────┬───────────┘ ◀─ relevant pieces ──┐   └──────────────┘
           │                                  │
           ▼                        ┌─────────┴────────┐
 [Answer in the console]            │ RAG (Phase 5)    │
  markdown, tables, colours         │ my documents     │
                                    └──────────────────┘
```

**Key idea:** the brain doesn't run anything directly. It gets a list of tools (Python functions with their description) and decides which one to use and with which parameters. Our code runs the tool, gives the result back to the brain and it writes the final answer.

The **`/` commands** don't go through the model: the code runs them directly, so they're instant and exact.

**Languages:** every text the user sees goes through `t("key")` (`echo/language.py`), which looks it up in `echo/texts/es.py` / `en.py` (interface) and `tools_es.py` / `tools_en.py` (tools). The tools' docstrings are the English descriptions; the Spanish ones are in `DESCRIPTIONS` of `tools_es.py`, and `for_model()` gives the model the ones of the current language. The tool names, their parameters and their values (`"play"`, `"song"`...) are always in English.

### 3.1 Controls

| Action | How |
|---|---|
| Open Echo | Desktop shortcut, or `Ctrl+Alt+Shift+E` from anywhere (the shortcut's key) |
| Stop an answer | `Ctrl+C` (Echo stays open) |
| Close Echo | `/exit`, `Ctrl+C` with an empty line, or telling it "shut down" (asks for confirmation) |
| Complete | `Tab`: commands and, since Phase 4, file paths |
| History | `↑` / `↓`, saved between sessions in `data/` |
| Grey suggestion | `→` accepts a word; `Ctrl+→`, the whole of it |
| Editing | Like in Windows: `Ctrl+←/→` jump words, `Ctrl+Backspace/Del` delete words, `Shift+arrows` and `Ctrl+A` select, `Ctrl+C/X/V` with a selection, `Ctrl+Z/Y` |
| Language | `/language` (or `/idioma`), or telling it "switch to English" |

- **Opening and closing Ollama:** if Ollama is closed, Echo opens it in the background (`ollama serve`, without a window) and closes it on exit; if it was already open, it leaves it alone. The model preloads into the graphics card while I type.
- **Freeing memory:** Ollama keeps the model loaded for 5 minutes after using it. On exit, Echo asks it to unload it right away (`keep_alive=0`) to free the graphics card.
- **Alerts:** reminders go off even while I'm typing, without erasing what I've written, with a sound and a Windows notification.

---

## 4. Folder structure

```
echo/
├── CLAUDE.md                  ← this file
├── README.md                  ← project documentation (README.es.md: Spanish copy)
├── INSTALL.md                 ← installation from scratch, for other computers (INSTALL.es.md: Spanish copy)
├── LICENSE                    ← MIT license
├── CHANGELOG.md               ← changes per version
├── requirements.txt
├── .gitignore                 ← what is NEVER committed
├── .gitattributes             ← consistent line endings
├── .pre-commit-config.yaml    ← automatic checks of every commit
├── .env.example               ← secrets template (empty)
├── config.yaml                ← default settings, without personal data
├── config.local.yaml          ← my personal settings (NOT committed)
├── main.py                    ← entry point
├── extras/
│   └── google_calendar.gs     ← Google Apps Script to sync the calendar
├── echo/
│   ├── __init__.py
│   ├── config.py          ← loads config.yaml + config.local.yaml (and translates old keys and data file names)
│   ├── language.py        ← chosen language (Spanish/English) and t("key") for the texts (Phase 7)
│   ├── texts/             ← user-facing texts: es.py/en.py (interface) and tools_es.py/tools_en.py (tools), same keys
│   ├── google_calendar.py ← talks to the Google Calendar script (calendar sync)
│   ├── brain.py           ← connection with Ollama, history and tool loop
│   ├── server.py          ← opens Ollama if it's closed and closes it on exit
│   ├── notify.py          ← sound and Windows notification for alerts
│   ├── dates.py           ← shared date parsing, Spanish and English (done by code, not the model)
│   ├── console.py         ← interface: input, completion, colours (Phase 3)
│   ├── keys.py            ← Windows-like editing shortcuts (Ctrl+arrows, Ctrl+Z...)
│   ├── commands.py        ← own commands: /help, /forget, /model, /language... (Phase 3)
│   ├── direct_commands.py ← /calendar, /notes, /weather, /calc, /morning... (Phases 4 and 6)
│   ├── attachments.py     ← attaching files to the message with @path (Phase 4)
│   ├── conversations.py   ← saving, resuming and exporting conversations (Phase 4)
│   ├── conversation_commands.py ← /save, /load and /export (Phase 4)
│   ├── documents.py       ← RAG: indexing and searching my documents (Phase 5)
│   ├── document_commands.py ← /docs and /docs reindex (Phase 5)
│   ├── memory.py          ← long-term memory (Phase 6)
│   ├── memory_commands.py ← /memory (Phase 6)
│   └── tools/
│       ├── __init__.py    ← tool registry, confirmations and descriptions per language
│       ├── system.py      ← time, date, CPU, RAM, battery
│       ├── apps.py        ← opening programs and websites
│       ├── close.py       ← closing programs (forcing, with confirmation)
│       ├── control.py     ← shutting Echo itself down (with confirmation)
│       ├── web.py         ← internet searches
│       ├── weather.py     ← weather with Open-Meteo
│       ├── calculator.py  ← exact calculations (ast, no eval)
│       ├── conversions.py ← units and currencies (Frankfurter)
│       ├── files.py       ← finding, reading and listing files (read only)
│       ├── open_file.py   ← opening files and folders with their program (allow list)
│       ├── language.py    ← changing the language by asking ("switch to English") (Phase 7)
│       ├── clipboard.py   ← reading what's copied and copying text (Windows API)
│       ├── rag.py         ← search_documents (uses echo/documents.py)
│       ├── memory.py      ← remember and forget (uses echo/memory.py)
│       ├── media.py       ← music and volume
│       ├── spotify.py     ← Spotify (official API)
│       ├── reminders.py   ← timers and reminders
│       ├── calendar.py    ← calendar: exams, appointments... (and Google sync)
│       └── notes.py       ← quick notes
├── data/                      ← notes, reminders, history, memory (NOT committed)
└── logs/                      ← logs (NOT committed)
```

---

## 5. Plan by phases

### Phase 0 – Prepare the environment
- [x] Install Python 3.11+ and VS Code (with the Python extension).
- [x] Install Ollama and download the model: `ollama pull qwen3:8b` (or `qwen3:4b`).
- [x] Try the model in the terminal: `ollama run qwen3:8b`.
- [x] Create the project folder, a virtual environment (`python -m venv .venv`) and activate it.
- [x] Create `requirements.txt`, `config.yaml`, `config.local.yaml` and `.env.example`.
- [x] Start the git repository with the `main` branch and set git up as in section 6.
- [x] Create `.gitignore`, `.gitattributes` and `.pre-commit-config.yaml`.
- [x] Install the hooks: `pre-commit install --hook-type pre-commit --hook-type commit-msg`.
- [x] Create an initial `README.md` and an empty `CHANGELOG.md`.
- [x] First commit.
- [x] Create a GitHub repository and connect it (public: clean history and MIT license).

**Done when:** I can talk to Qwen3 from the terminal and the repository rejects a commit with a badly written message.

### Phase 1 – Text brain
- [x] `brain.py`: connect to Ollama with the `ollama` Python library.
- [x] Write the *system prompt* with Echo's personality (polite, a bit ironic, short answers).
- [x] Keep the conversation history so it remembers what was said in the session.
- [x] `main.py`: a loop in the terminal where I write and Echo answers.

**Done when:** I can chat with Echo in text and it keeps the thread.

### Phase 2 – Tools (the "hands")
- [x] Create the tool registry in `tools/__init__.py`.
- [x] Implement the *tool calling* loop: the model asks for a tool → we run it → we give it the result → it answers.
- [x] First tools:
  - [x] Time and date.
  - [x] Computer status (CPU, RAM, battery).
  - [x] Opening programs and websites.
  - [x] Searching the internet and summarising the results.
  - [x] The weather in my city.
  - [x] Music control: play, pause, next, previous, restart, shuffle and repeat, and what's playing (Windows media panel with `winrt`). Volume: up, down, set %, mute and unmute (volume keys).
  - [x] Spotify (API, Premium): play a song, artist, album, playlist or my liked songs, and add to the queue (`tools/spotify.py`).
  - [x] Timers and reminders (`tools/reminders.py` + `notify.py`): saved in `data/reminders.json`, they alert in the chat, with a sound and a Windows notification; deleting asks for confirmation.
  - [x] Calendar (exams, doctor's appointments...): saved in `data/calendar.json` (not committed), with tools to add, view by period, search and delete (with confirmation). It isn't put whole into the context: the model looks up only what it needs. When adding with a time, it asks if I want an earlier alert.
  - [x] Quick notes (`tools/notes.py`): create, add to a note (lists), view, search, remove a line and delete (these two with confirmation). Saved in `data/notes.json`.
- [x] Confirmation system for sensitive actions (`@needs_confirmation`; without confirmation, it doesn't run).
  - [x] Closing programs from the allow list: nicely first without asking; if it doesn't close, the tool asks whether to force it (`ask_user`).

**Done when:** in text I tell it "open Spotify and tell me what the weather's like tomorrow" and it does it.

> The original Phases 3 and 4 (hearing, voice and "Hey Echo") were dropped in October 2026: see the change of course in section 1.

### Phase 3 – A nice console
- [x] Add `rich` and `prompt_toolkit` (`build(deps)` commit).
- [x] `console.py`: welcome, styled input, answers in markdown (lists, tables, code), "thinking…" animation and a notice of which tool it uses.
- [x] `commands.py`: own `/` commands with a registry similar to the tools': `/help`, `/forget`, `/exit`, `/clear`, `/tools`, `/model`...
- [x] Tab completion of the commands (with their description) and ↑/↓ history saved in `data/`.
- [x] Bottom bar with the model, the pending reminders and the shortcuts.
- [x] Styled confirmations and reminder alerts, without erasing what I'm typing.
- [x] Adapt the personality to text: it can now use lists, tables and longer answers when they help.
- [x] On exit, unload the Ollama model (`keep_alive=0`).
- [x] Colours configurable in `config.yaml` (theme).

**Done when:** I open Echo, type `/h` + Tab and `/help` completes; I ask it "what do I have this week?" and see it in a nice table.

### Phase 4 – More tools
- [x] Direct commands, without the model: `/calendar [today|week|month]`, `/notes [name]`, `/reminders`, `/weather [city]`.
- [x] Files (read only and in folders allowed in `config.yaml`): find, read and summarise. Text, code, PDF and Word, in parts.
- [x] Attach a file to the message with `@path`, with Tab completion of paths.
- [x] Clipboard: read what's copied ("summarise what I've copied") and copy the last answer (`/copy`). Also "copy that".
- [x] Exact calculator and unit conversions, done by code (the model doesn't calculate). Also currencies and the `/calc` and `/convert` commands.
- [x] Save, resume and export conversations (`/save`, `/load`, `/export` to `.md`). Saved in `data/conversations/` and exported to `Documents/Echo/`.

**Done when:** "summarise @notes.txt" works completing the path with Tab, and `/calendar week` comes out instantly.

### Phase 5 – Documents (RAG)
- [x] Decide which documents to index: the same folders Echo can read (Documents, Desktop and Downloads), with the same safety rules.
- [x] Download the embeddings model in Ollama (`qwen3-embedding:0.6b`).
- [x] `documents.py`: read `.txt`, `.md`, `.pdf` and `.docx`, split them, compute their embeddings and save them in SQLite (`data/documents.sqlite`). No `numpy`.
- [x] `search_documents` tool (`tools/rag.py`): the model gets only the relevant pieces and cites the file.
- [x] `/docs` (list) and `/docs reindex` (only what changed) commands. It also updates itself when Echo opens and before every search.

**Done when:** I ask something that's only in one of my documents and it answers well, citing the file.

### Phase 6 – Memory and daily summary
- [x] Long-term memory: "remember that..." saves facts about me and brings them back when relevant (reuses the RAG search). See (`/memory`) and delete memories (`forget`, with confirmation). In `echo/memory.py` + `tools/memory.py`, saved in `data/memory.sqlite`.
- [x] `/morning`: today's weather, calendar and reminders in a panel, and tomorrow's (in `direct_commands.py`).
- [x] Show that summary when opening Echo in the morning: before `morning.until` (13 h), once a day (`data/last_morning.txt`); turned off with `morning.on_open: false`.

**Done when:** I tell it a fact in one session, close Echo and in another session it uses it without me repeating it.

### Phase 7 – Bilingual Echo (Spanish and English)
Decided (15/12/2026): the user picks the language the first time they open Echo and changes it whenever they want (`/language` or by asking). The tool descriptions are **one per language** (the model sees the ones of the chosen language). In English, numeric dates are also **day/month** (05/10 = 5 October). Also decided: the code, the docs and the commits are all in English (Spanish only for what the user sees), with the configuration keys and data files renamed and migrated automatically.
- [x] Step 1 – Base: `echo/language.py` (`t("key")`, saved in `data/language.txt`), `echo/texts/es.py` and `en.py`, question on first launch, `/language` (and `/idioma`), `change_language` tool, personality and today's date per language, confirmations that accept `y/yes`.
- [x] Step 2 – Interface: console, commands, `/help`, panels, bar, alerts and notifications with `t()`.
- [x] Step 3 – What the code understands in English: dates ("tomorrow", "next Friday", "October 16"), times ("3pm"), "remember that...", plurals and periods ("this week").
- [x] Step 4 – Tools: descriptions per language (`DESCRIPTIONS` in `tools_es.py`, `for_model()`) and the messages they return; weather, `/morning`, memory and RAG. The whole code translated to English (modules, functions, variables, config keys, data files).
- [x] Step 5 – Documentation in English with Spanish copies (`README.md` / `README.es.md`, `INSTALL.md` / `INSTALL.es.md`), CHANGELOG and this file in English.
- [ ] Merge `refactor/english` into `main`, GitHub description in English and tag `v0.7.0`.

**Done when:** I open Echo for the first time, choose English, and everything (interface, answers, "remind me tomorrow at 10", `/calendar this week`) works in English; I say "cambia el idioma a español" and everything is in Spanish again.

---

## 6. Git, documentation and privacy

### 6.1 Privacy: what is NEVER committed

Golden rule: **personal data only exists on my computer.** It's never committed to the repository, even if it's private.

Never committed:
- Personal data: real name, address, city, phone, email, contacts, calendar, notes, reminders, Echo's memory.
- Audio recordings (`*.wav`, `*.mp3`, etc.) and the history of what I write to Echo.
- Secrets: keys, tokens, passwords (`.env`).
- Personal configuration (`config.local.yaml`).
- The `data/`, `logs/`, `models/` folders and the `.venv/` virtual environment.
- Absolute paths of my computer that reveal my user (for example `C:\Users\myname\...`): use relative paths or `pathlib.Path.home()`.

The `.gitignore` must include at least:
```gitignore
# Environment and caches
.venv/
__pycache__/
*.pyc
.ruff_cache/

# Personal data and secrets
.env
config.local.yaml
data/
logs/
*.log

# Audio and models
models/
*.wav
*.mp3
*.ogg
*.onnx

# Operating system and editor
.DS_Store
Thumbs.db
.vscode/settings.json
```

For every file with personal data there's a template without data that is committed (`.env.example`, and `config.yaml` with neutral values), so the project can be installed without knowing my data.

**If something sensitive is ever committed by mistake:** tell me right away, change the affected key or data if possible, and clean the history (for example with `git filter-repo`) **only after explaining it to me and with my permission**.

### 6.2 Automatic checks (pre-commit)

We use `pre-commit` (free) so every commit is checked by itself before being created. `.pre-commit-config.yaml` must include:

- **gitleaks** → detects keys, tokens and passwords.
- **detect-private-key** → detects private keys.
- **check-added-large-files** → blocks large files (for example, models or audio that slip in).
- **check-merge-conflict**, **check-yaml**, **end-of-file-fixer**, **trailing-whitespace** → basic cleanup.
- **ruff** and **ruff-format** → Python errors and format.
- **conventional-pre-commit** (in the `commit-msg` stage) → rejects messages that don't follow Conventional Commits.
- A local hook that blocks any file of `data/`, `logs/`, `models/`, `.env` or `config.local.yaml` even if someone forces the `git add`.

Use pinned versions of every hook and update them from time to time with `pre-commit autoupdate`. If a hook fails, fix the problem; **never** use `--no-verify` to skip it.

### 6.3 Conventional Commits

Format: `type(scope): description`, **all in English**, lowercase, imperative and without a final full stop.

- **Project scopes:** `brain`, `console`, `tools`, `rag`, `memory`, `config`, `docs`, `deps`.

| Type | When |
|---|---|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `refactor` | A code change that neither adds nor fixes anything |
| `perf` | Performance improvement |
| `test` | Adding or changing tests |
| `style` | Formatting, no logic changes |
| `build` | Dependencies or packaging |
| `chore` | Maintenance and configuration |
| `ci` | Automation |

Examples:
```
feat(tools): add a tool to check the weather
fix(console): don't erase what I'm typing when an alert goes off
docs: explain how to install Ollama in the README
chore(deps): update rich
```

(Commits before December 2026 have their description in Spanish.)

Changes that break something existing: add `!` (`feat(config)!: ...`) and explain it in the body with `BREAKING CHANGE:`.

### 6.4 How to work with commits

- **Small, atomic** commits: one logical change per commit. Don't mix a new feature with a fix.
- Claude **prepares** the commit: checks `git status` and `git diff`, makes sure there's nothing personal, adds only the needed files (never a blind `git add .`) and proposes the message. **It creates it only when I approve it.**
- **Never** `push`, `push --force`, `rebase`, `reset --hard` or rewrite history without asking me first.
- Before every commit: the code works, the hooks pass, and if something that affects usage changes, the README is updated in that same commit or in a `docs` one right after.

### 6.5 Branches and versions

- `main` always stable: what's there works.
- Every task in its branch: `feat/weather`, `fix/completion`, `docs/readme`... and it's merged into `main` when it works.
- Semantic versioning with tags at the end of each phase: Phase 1 → `v0.1.0`, Phase 2 → `v0.2.0`... Small fixes → `v0.2.1`. When everything really works → `v1.0.0`.
- When creating each version, update `CHANGELOG.md` grouping the commits by type.

### 6.6 README and documentation

The documentation is **in English**, with a Spanish copy of what a user reads: `README.md` + `README.es.md` and `INSTALL.md` + `INSTALL.es.md`. When one changes, the other changes in the same commit. `CHANGELOG.md` and this file are only in English.

The `README.md` is kept **always up to date** and explains:
- What Echo is and what it can do (updated tool list).
- Requirements (system, RAM, Python, Ollama).
- Step by step installation, including copying `config.yaml` to `config.local.yaml` and `.env.example` to `.env`.
- How to use it and example requests.
- Project structure and how to add a new tool.
- Project status and phases.
- Common problems and solutions.

Without personal data: not my name, not my city, no screenshots with private information.

### 6.7 Initial git setup

```bash
git init -b main
git config user.name "my-user"
git config user.email "my-noreply-email"   # GitHub offers a "noreply" email so the real one isn't exposed
git config core.autocrlf input            # on Windows: true
```

Minimal `.gitattributes`:
```
* text=auto eol=lf
*.bat text eol=crlf
*.ps1 text eol=crlf
```

GitHub repository: **public** (`marcoslgl/Echo`). On 15 December 2026 the whole history was reviewed (every branch and tag): no keys (gitleaks), and the few personal data there were (my name and my city in two examples, my full name as the author of a commit) were removed by rewriting the history with `git filter-repo`. MIT license. Before every `push`, check nothing personal slipped in.

---

## 7. Rules for the AI that helps me code

- Explain what you do, in Spanish: I'm learning and I want to understand the code, not just copy it.
- Go **step by step**, one phase at a time. Don't get ahead of future phases.
- **Simple, readable** code, with comments where they help. Code, comments, docstrings, names and commits in **English**; texts the user sees go through `t("key")`, in `echo/texts/` (always in both languages, with the same keys).
- Every new tool goes in its own file inside `echo/tools/`, with a clear English docstring for the model and its Spanish description in `DESCRIPTIONS` (`echo/texts/tools_es.py`). Names, parameters and their values in English.
- No paid services. If something needs an API key, tell me first.
- Dangerous actions (deleting, running commands, sending messages) **always** with confirmation.
- Before calling something done, tell me how to test it.
- When finishing each task, update the **Current status** section of this file.
- Keep `README.md` (and `README.es.md`) up to date every time something changes how Echo is installed or used.
- Follow section 6 for everything git-related: Conventional Commits, small commits, and never create a commit or push without my approval.
- **Never** write personal data in files that are committed. If you need a piece of my data (city, name...), it goes in `config.local.yaml`.
- If you add a dependency, update `requirements.txt` and make a `build(deps)` commit.
- The console is part of the project: make sure it looks good and is comfortable, but if something in the interface fails, what I type and my data are never lost.

---

## 8. Current status

- **Operating system:** Windows 11 Pro (64 bit, build 26200)
- **CPU:** Intel Core i7-13620H
- **RAM / graphics card:** 30 GB of RAM · NVIDIA GeForce RTX 4060 Laptop (8 GB of VRAM, driver 616.56) + integrated Intel UHD
- **Installed software:** Python 3.12.10 (default for `python`) and 3.14.7 (default for `py`) · git 2.55 · Ollama 0.35.0 · pre-commit 4.6 (inside `.venv`)
- **Virtual environment:** `.venv` with Python 3.12
- **Chosen model:** `qwen3:8b`. Fits entirely in the GPU (100 % GPU, ~5.6 GB) and answers in ~1 s once loaded.
- **Current phase:** Phase 7 (bilingual Echo), steps 1 to 5 done in the `refactor/english` branch (on top of `feat/idioma`), not merged into `main` yet. Phases 0 to 6 are finished (`v0.6.0`).
- **Last task done:** translating the whole project to English, by groups: interface texts in both languages; the brain and the memory; RAG, conversations, attachments, server, notifications and Google Calendar; the tools (English names, parameters and values, descriptions per language); dates and times in English; and the documentation (README, INSTALL, CHANGELOG and this file in English, with Spanish copies of README and INSTALL). Every group tested with real chats in both languages. The old data files and config keys are migrated by `echo/config.py`. Before that: Phase 7 step 1; preparing the project to share it (`INSTALL.md`, MIT license, history cleaned of personal data); two-way Google Calendar sync with Apps Script; `open_file`; removing emojis from the answers. The history of earlier phases is in `CHANGELOG.md`.
- **Next step:** merge `refactor/english` into `main`, update the GitHub description in English and tag `v0.7.0` (I push). Then use Echo every day and fix what fails; when everything really works, `v1.0.0`. Pending ideas: make Echo detect when the model promises to use a tool without calling it; watch the context with 40 tools.

## 9. Notes and problems found

_(Writing down errors, solutions and things to remember.)_

- **Python:** `py` opens 3.14 by default. For the virtual environment always use 3.12 (`py -3.12 -m venv .venv`), because some libraries may not support 3.14 yet.
- **VRAM:** Windows shows 4 GB for the RTX 4060, but it has 8 GB. To see the real figure: `nvidia-smi`.
- **Ollama:** no need to sign in to the app; "continue locally" is enough. After installing it, VS Code must be restarted for the terminal to find `ollama`.
- **Slow first answer:** the first request takes a while (it loads the model into the GPU); the next ones ~1 s. Ollama unloads it from the GPU after 5 min unused.
- **The model gets concrete facts wrong** (it said Madrid is 2 h ahead of London; it's 1 h). That's why the time, the weather, etc. always go through tools.
- **Activating the environment in PowerShell:** `.venv\Scripts\Activate.ps1`. If there's a permissions error: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **PowerShell 5.1 and UTF-8:** `Set-Content -Encoding utf8` adds an invisible BOM at the start of the file, and that can break tools (e.g. the Conventional Commits hook). To write text files, better the editor or Bash.
- **Qwen3 and *thinking* mode:** by default Qwen3 "thinks" before answering (slower). In `brain.py` we turn it off with `think=False`.
- **The model doesn't always obey the system prompt:** sometimes it ends with a question or slips in an emoji.
- **Tools and docstrings:** the `ollama` library turns the function into the description the model sees from the docstring (first line + `Args:` section). Note: it marks as required even the parameters with a default value. With the descriptions per language, `for_model()` gives it `functools.wraps` copies with the other `__doc__`.
- **Ruff and `noqa`:** ruff removes the `# noqa` of rules that aren't enabled; explanations go in normal comments.
- **The model doesn't know what day it is:** without the date in the system prompt, it assumes the year of its training data (it searched "World Cup 2022" in 2026). That's why `brain.py` adds today's date (only the date, so the start of the prompt doesn't change every minute).
- **Hallucinations with tools:** if the results don't have the fact, the model tends to fill it in from memory (it made up the 2026 World Cup final copying 2022's). Mitigated with a rule in the system prompt and docstrings that say when to use each search. Always check answers with concrete facts.
- **Closing programs on Windows:** the process name doesn't always match the program's (VS Code = `Code.exe`, calculator = `CalculatorApp.exe`). `close.py` reads what each `.lnk` points to with PowerShell (`WScript.Shell`) and compares with `psutil`. Discord, Steam, etc. hide next to the clock instead of closing with the X.
- **Backslashes in scripts:** when writing Windows paths from bash + Python, `\a` became an invisible character. To edit text with paths, use a script in a file or the editor.
- **Music on Windows (SMTC):** the Windows media panel (`winrt-Windows.Media.Control`) gives the title, artist, state and position of any player. To repeat, the number of the mode is passed (0 off, 1 song, 2 list), so the `winrt-Windows.Media` package isn't needed.
- **"Previous" in Spotify:** if the song has been playing for more than ~3 s, the first press only restarts it. `media.py` looks at the position and presses twice if needed.
- **Volume keys:** each press changes 2 %. Turning the volume up always unmutes (trick to mute/unmute without knowing the state). If several keys are pressed very quickly, Windows skips some: a pause between them is needed.
- **Ollama's context:** it uses 4096 tokens by default, and just the personality + 17 tools took ~2700. When full, Ollama cuts from the start and the personality was lost (it started using emojis, lists...). Now `brain.context: 8192` (`num_ctx`): fits entirely in the GPU (6.2 GB). With 12288 it no longer fits and partly goes to the CPU.
- **Spotify, development mode (February 2026 changes):** owner with Premium, max. 5 users, search with at most 10 results and several endpoints removed. `market="from_token"` in the search gives 403 "Insufficient client scope" (it would need `user-read-private`): it's removed and Spotify uses the account's country anyway.
- **Spotify on Windows:** `start_playback(uris=[song])` doesn't play on the Store app; the song is played inside its album (`context_uri` + `offset`). The PC app doesn't show up in `devices()` until it's open: `spotify.py` opens it and waits, and never picks an inactive phone.
- **Launching Echo on Windows:** a `.bat` makes Ctrl+C ask "Terminate batch job?". That's why the desktop shortcut points directly to `.venv\Scripts\python.exe main.py` (starting in the project folder) and `iniciar_echo.bat` was removed.
- **Parameters the model leaves out:** if a parameter is 0 or empty, the model sometimes doesn't send it and Python fails ("missing required argument"). Every tool must have defaults in its optional parameters.
- **Relative dates:** the model calculates "Monday" wrong (it put Saturday the 10th instead of Monday the 5th). `create_reminder` gets the day in words ("monday", "tomorrow"...) and the code calculates the date. Note: removing accents doesn't touch the ñ ("mañana").
- **Emojis and lists:** even seeing the whole system prompt, Qwen3 8B sometimes uses them. Lists and tables are allowed since Phase 3. Emojis aren't: the personality says "no emojis" and, as it skips that anyway ("¡Éxito en tu examen! 🚀"), `brain.py` removes them from every piece of the answer before showing it and saving it in the history (if it sees its old ones, it keeps using them). It keeps ✓ ✗, °, € and arrows. Careful when writing the regular expression from Claude: the 4-digit codes (backslash, lowercase u and 4 digits) reach the file converted into the character, and two are invisible; with uppercase U and 8 digits they arrive as they are.
- **Deleting by number is dangerous:** when asking "delete the wifi note" the model sent the number of another note (the confirmation, which shows the title, stopped it). Notes, calendar and reminders are deleted by name: if there are several similar ones, the tool doesn't delete anything and the model asks which. Lists no longer show numbers.
- **"Tomorrow's" weather:** if the model asked for 1 day of forecast, it counted today's as tomorrow's. `get_weather` always gets at least 3 days.
- **Spotify as a program:** the Store app has no shortcut; to open/close it, it's in `apps` of my `config.local.yaml` as `"spotify:"`.
- **Several tools at once:** when the model asked for two tools in the same round, it answered only "Anything else...?" without saying what it had done. Fixed with a rule in the system prompt: after using tools, always say what was done.
- **The model makes up parameter data:** times ("09:00", "00:00") when I don't say them and cities ("Madrid"). Remedies: say so in the docstring, treat "00:00" as no time and put my city in the weather description at start-up (a `DESCRIPTION_VALUES` placeholder, without writing it in the code).
- **Voice (dropped, `archivo/voz` branch):** Whisper `small` on CPU took ~2 s per sentence but understood proper names badly ("Hoke" → "joque") and cut the start if I spoke right away; `large-v3-turbo` got a bit more right but took ~7 s on CPU. Piper sounded good and was fast (~0.4 s). If `winrt` loads before `onnxruntime`, Python closes abruptly (segmentation fault).
- **Opening Echo with the keyboard:** the desktop shortcut `Echo.lnk` has the shortcut key `Ctrl+Alt+Shift+E` (set in Properties or with `WScript.Shell`, `Hotkey` property). Windows only honours it on desktop or Start menu shortcuts. `Ctrl+Alt+letter` isn't a good idea: on a Spanish keyboard it equals `AltGr` (`AltGr+E` = €). If the shortcut is deleted and restored from the Recycle Bin, the key stops working (even changing it in Properties): Explorer lets it go and doesn't register it again. Fixed by restarting Explorer (Task Manager → Windows Explorer → Restart). To check it: `RegisterHotKey` from `user32` fails if the key is taken (by Explorer, if it works) and succeeds if it's free.
- **rich and named styles:** `"bold accent"` works inside brackets (`[bold accent]...[/]`) but fails as a loose style (`header_style=`, `style=`): it raises `MissingStyle` and closed Echo. That's why the theme defines styles already combined.
- **An error mustn't close the window:** with the shortcut, if Python fails the window closes and nothing is seen. `main.py` catches the errors, shows them and saves the details in `logs/errors.log`.
- **The model asks for confirmation on its own:** if the docstring says "asks for confirmation automatically", the model asks "are you sure?" in writing instead of calling the tool and loops. The docstrings say "call it directly" and the personality forbids confirming in writing.
- **Empty parameters:** the model fills in with something a parameter that should be empty (it put "today" in the calendar). Giving it an explicit value for that case works better ("next days").
- **Safe calculator:** never `eval()` (it would run any code). `calculator.py` walks the `ast` tree and only accepts numbers, operations and functions from a list; it limits exponents and factorials so `9^9^9^9` doesn't hang Echo. Python doesn't convert to text integers of more than 4300 digits: they're caught as "too big".
- **Frankfurter and `urllib`:** it answers 403 to requests with Python's default `User-Agent` (`Python-urllib`). An own one must be sent (`Echo`).
- **Context full of tools:** with 30 tools, personality + descriptions take ~4900 of the 8192 tokens. With more tools, descriptions will have to be shortened or `brain.context` raised (with 12288 it no longer fits entirely in the GPU).
- **Reading files without filling the context:** at 10240 tokens the model no longer fits entirely in the GPU (92 %), so it stays at 8192. That's why `read_file` gives parts of 3000 characters and the brain trims old turns when the history goes over `brain.history_chars` (7000); otherwise Ollama would cut by itself from the start and the personality would be lost. With files the prompt is around 6500 tokens.
- **Forbidden folders, only below the allowed one:** checking `.ssh`, `appdata`... in the whole path blocked allowed folders that live inside `AppData`. Only the part of the path below the allowed folder is checked.
- **The model makes up file names:** it passes `ensayo_IA` or "electricity bill". The search goes by words (without "de", "la", "the"...) and treats `_`, `-` and `.` as spaces. The personality has to tell it that it CAN read files, or it answers "I don't have access".
- **pypdf writes warnings** ("EOF marker not found") that show up in the middle of the console: silenced with `logging.getLogger("pypdf").setLevel(logging.ERROR)`.
- **Tab in prompt_toolkit:** by default it moves to the next menu option (like ↓), and there was no way to "accept" a folder and go on. `console.py` changes Tab (only with the menu open) to apply the highlighted option and, if it's a folder, open the menu again.
- **`@` in the text:** it only counts as an attachment at the start or after a space (so `juan@gmail.com` isn't one), and the final punctuation isn't part of the path (`what's in @notes.md?` → `notes.md`). For prompt_toolkit's completion to work with spaces, the path goes in quotes: `@"Desktop/electricity bill.docx"`.
- **Clipboard with ctypes:** the `argtypes` and `restype` of every Windows function must be declared; otherwise, on 64 bits the pointers are cut to 32 bits and it fails. The memory given with `SetClipboardData` becomes Windows' (it isn't freed), unless it's rejected. If another program has the clipboard open, it retries a few times.
- **The model and the clipboard:** without a rule in the personality, to "summarise what I've copied" it answered without reading it and made up the text ("What time is it?", taken from the tool descriptions). It also saved translations in the clipboard without showing them: copy only if explicitly asked. And the instruction of what to do with the text works better AFTER the text than before.
- **Showing a text as it is:** to "what do I have in the clipboard?" the model often gave a summary instead of the text. I tried a `show` parameter so the model could choose between "see" and "do something", but it chose badly. The reliable way: the code always shows what was read in a panel (`show_user()`, like `ask_user()`), and the model only comments. A fixed sentence like "answer only: «This is what you have copied»" doesn't work either: it used it when asked to translate too. And after reading a text, the model forgot the request (described instead of correcting): repeating it at the end of the result (`user_request()`) fixes it.
- **Saving the history as JSON:** the model's messages are `Message` objects of the `ollama` library (not dictionaries): they're turned into dictionaries with `model_dump(exclude_none=True)`. When loading them, the `ollama` client accepts the dictionaries as they are, `tool_calls` included. It's written first to a `.tmp` and then renamed, so a saved conversation isn't left half-written if something fails.
- **Ollama closed and `stream=True`:** without stream, the `ollama` library turns the connection failure into a `ConnectionError`; with stream the raw `httpx` error arrives (`ConnectError`, WinError 10061) and Echo gave a generic "Something failed". `brain.py` translates it to `ConnectionError` so the "Is Ollama open?" notice shows up.
- **Opening Ollama from Echo:** `ollama serve` listens on the port right away, but takes ~15 s to answer (it looks for the graphics card) and another ~14 s to load the model. That's why it's done in a separate thread and you can type meanwhile: the requests wait until it's ready. To know if it's open it isn't asked (with Ollama closed, Windows takes ~4 s to give up on the refused connection): `psutil` checks whether something listens on port 11434. On exit, the model is unloaded first (`keep_alive=0`) and then the process is ended: nothing stays open.
- **Dates as we say them:** the model passes the day as it is ("viernes 16", "16 de octubre") and the old date parser only understood "lunes", "15/10" or "2026-10-15". The tool answered "Ask the user what day it is" and the model asked in a loop even when told. Now `dates.py` understands those forms in both languages (the number rules; the weekday name is ignored), and if it still doesn't understand the day, the message tells the model to retry with `DD/MM` instead of asking me. But the model sometimes drops the number and sends only "viernes" (3 out of 5 times with "el viernes 16 tengo..."), and that's next Friday (the 9th): `complete_day` looks in my message (`user_request()`) for that weekday with a number after it and uses it.
- **Editing keys in prompt_toolkit:** it comes with Emacs shortcuts (`Ctrl+A` = start of line, `Ctrl+Z` types a character, `Ctrl+→` goes to the end of the word). `echo/keys.py` swaps them for Windows ones; they go after `console.py`'s in `merge_key_bindings` to win if they match (so `Ctrl+C` with a selection copies). Traps: `Backspace` and `Ctrl+Backspace` arrive as the same key (`c-h`) and only the character changes (`\x08` or `\x7f`), the other way round in Windows Terminal (VT mode) than in the classic console; the VS Code terminal sends `Ctrl+W`. And every shortcut saves an undo point first that empties the redo list: `Ctrl+Z`/`Ctrl+Y` use `save_before=False`.
- **Deleting when there are several equal ones:** with several matches, the tool didn't delete and asked the model to ask which; with two identical copies there was no way to choose and the model made up excuses ("the system doesn't allow..."). Now: identical copies → it deletes one (with confirmation); `all=true` → deletes them all with a single confirmation that lists them; if they're different, the message reminds the model that `all` exists. And searching "exámenes" didn't find "Examen de física": `matches()` compares by words and tries the singular.
- **Deleting by date:** to "remove the appointments on 16 October" the model sends `text="16 de octubre"`, which isn't in any title. If the text doesn't fit any name, `delete_event` looks for a date inside (`split_date()`) and filters by that day (and by the remaining words, if they say something). First the name and then the date, so "Examen tema 3" isn't read as the 3rd. Also the model doesn't always set `all=true` with "the appointments": `asks_for_several()` checks if my message is plural. The confirmation always lists what it's going to delete.
- **Confirmations and an empty Enter:** an extra Enter answered "no" and cancelled what I'd asked for. Now an empty answer asks again; still nothing is done until a "yes".
- **Outdated data:** to "which country won the last World Cup?" it answered Qatar 2022 from memory and, when corrected, argued. Qwen3 knows up to 2024 and doesn't search what it thinks it knows. Fixes: a rule in the personality (whatever may have changed, search it before answering; if I correct it, search instead of arguing) and a reminder at the end of the system prompt, next to the date. Even searching, "último mundial" without a year returns 2022 pages: `web.py` adds the current year to searches with "último", "actual", "latest", "current"... And DuckDuckGo sometimes raises "No results found" and works the next time: it retries 3 times, and if it fails the model is told the search failed (not that there's nothing).
- **RAG: what was learnt building it.** Ollama's vectors come normalised, so similarity is the dot product. With my notes, related things score 0.40–0.82 and unrelated ones ("tortilla recipe") < 0.26: threshold 0.35. `qwen3-embedding` searches better if the question is prefixed with `Instruct: ... Query: ` (the documents aren't). Always the same `num_ctx` (2048): if it changes, Ollama reloads the model. It fits in the graphics card together with `qwen3:8b` (2.1 + 6.2 GB) and the chat keeps answering in 0.5 s. A new Ollama client per search took 2.3 s (on Windows, `localhost` tries IPv6 first): the same one is always reused and it drops to 0.09 s. Some PDFs come out with one word per line: if it happens in more than 60 % of the lines, the text is joined. Files repeated in two folders: identical fragments are removed. If the splitting changes, `VERSION` (`PRAGMA user_version`) is raised and everything is reindexed by itself.
- **The model and the RAG:** with "when are the exams?" or "what's my timetable on Thursday?" it went only to the calendar. If the calendar finds nothing, its answer suggests trying `search_documents`. With the fragments, the prompt reaches ~7300 of 8192 tokens. With the memory (38 tools) it reached ~7700 and there was no room for long answers: the RAG gives 3 fragments instead of 4 (~7400). **To add more tools, descriptions will have to be shortened.**
- **Memory: what didn't work.** (1) Letting the model save with `remember`: half the time it said "I'll remember it" without calling the tool, and embellished the fact ("an important tournament"). Now, if the message starts with "remember that..." / "recuerda que...", the code saves it in my own words. (2) Putting the memories in a separate `system` message: Qwen3's template in Ollama joins all the `system` ones at the start (it breaks prompt reuse and confused the model). They go at the end of my message, in the copy that's sent. (3) Notes with "answer without searching" or "it's the ONLY thing you know": the model stopped using tools for everything (the weather, from memory). The note only talks about the facts about me. (4) Without a note when there are no memories, to "what do you know about me?" it made up a whole life (age, city...): there's always a note, even if it's "you remember nothing". (5) Similarity isn't enough to know whether a fact corrects another ("my sister/my mother is called Ana" 0.85 > a real correction 0.79): from 0.75 I'm asked. (6) If the code saves by itself, the history is left with turns without tools and the model imitates them (after two "remember that" it answered the weather from memory, 1 in 4): it's written in the history as a call to `remember` with its result.
- **`suppress(Exception)` hides programming errors:** when changing what `notes()` returns, the brain failed unpacking it, the error was swallowed and the test "worked"... without memory. Always check that what's being tested is really in play.
- **Name clash:** `Brain` already had `self.context` (the `num_ctx`); naming the notes function the same overwrote it and Ollama got a function as the context size.
- **Practice data in the RAG:** the labs come with ~1000 `evento_XXXX.txt` files of a few words. They gave no fragments (they didn't spoil the searches), but `/docs` showed 1000 rows and walking them (checking permissions of each) added 0.7 s to every search. `documents.exclude` makes `files.walk()` not even enter those folders (0.11 s) and `/docs` summarises the ones without text. Short files are no longer marked as "scanned PDF" but as "too short".
- **Google Calendar: why Apps Script and not OAuth.** With Google Cloud and OAuth: the console asked for a card (it was the "free trial"; avoided by going straight to creating a project). Then, an app in "Testing" mode blocks whoever isn't in "Test users" (403 access_denied) and removes the permission every 7 days; publishing it requires a website and a privacy policy. With Google Apps Script (deployed as a web app, "Execute as: me", access "Anyone", protected with a key in the script properties) none of that is needed and the permission doesn't expire. Google answers the POST request with a 302 redirect to another address, where the answer is: `urllib` follows it by itself (it becomes a GET). If the script changes, a new version of the deployment must be published. The request keys (`clave`, `accion`...) and the `CLAVE` script property stay in Spanish so deployed scripts keep working.
- **Syncing without losing anything:** the calendar is touched at the same time by the tools and the thread that syncs every 5 minutes. An `RLock` keeps the sync from overwriting a just-added event, and the thread tries without waiting (`acquire(blocking=False)`): if someone is waiting for my "yes" to delete, it'll sync later. `calendar.json` is written to a `.tmp` and renamed, so the bar never reads the file half-written. Offline: adding works (uploaded later, without `google_id` = pending); deleting does nothing until it can delete it in Google too.
- **Opening files is running them:** on Windows, `os.startfile` of a `.py`, `.bat`, `.exe` or `.lnk` runs them. `open_file` only opens folders and types from an allow list (documents, pictures, audio and video; no `.docm`/`.xlsm`, which carry macros).
- **Cleaning the git history:** `git filter-repo --replace-text` (specific texts in every commit) and `--mailmap` (authors), on every branch and tag at once. The commit ids change and the ones left empty are removed. Before that, a full copy with `git clone --mirror` outside the project. To search for keys in the whole history, pre-commit's own gitleaks works (`~/.cache/pre-commit/.../gitleaks.exe git --log-opts=--all`).
- **The model promises and doesn't do:** to "tell me what's in BigDataAp" it answered from memory ("it's a file that possibly...") and "I'll use the read_file function, do you want me to?" without calling it. With questions about the content ("according to my notes, what is HDFS?") it does use the RAG and cites the file.
- **Translating to English (December 2026):** the data JSON keys were renamed (`titulo` → `title`...); each tool's `_load` translates old keys, and `config.py` renames old data files (only if the new one doesn't exist) and translates old config keys when reading. If an old Echo is still running while migrating, it keeps writing the old file (`agenda.json` stayed next to `calendar.json`): close every Echo before updating. In `tools/__init__.py`, `from echo.language import ...` (not `import echo.language as language`): the `echo.tools.language` submodule would shadow the name. In `calendar.py`, a parameter called `time` shadows the module: `from time import monotonic, sleep`.
