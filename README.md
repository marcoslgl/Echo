# Echo

*[Leer en español](README.es.md)*

A personal assistant for your computer that lives in the terminal, in **English or Spanish**,
inspired by Jarvis. It runs **100 % locally and for free**: you write to it, it understands
what you want, uses tools (opening programs, searching the internet, the weather, music,
your calendar...) and answers you.

> **Status:** phases 0 to 6 are done (`v0.6.0`): text chat with tools, a console with `/`
> commands, files, documents (RAG) and memory. Phase 7, a bilingual Echo, is almost
> finished. Next: using it every day and polishing what fails before `v1.0.0`.

## What it can do

Everything by text in the terminal:

| Tool | Example |
|---|---|
| Date and time | "What time is it?", "What day is it today?" |
| Computer status | "How's the computer doing?", "How much battery is left?" |
| Open programs | "Open the calculator", "Open Steam" (the `apps` list + desktop shortcuts) |
| Close programs | "Close Discord" (like pressing the X; if it doesn't close, it asks whether to force it) |
| Open websites | "Open youtube" (only http/https addresses) |
| Search the internet | "Who won the last World Cup?", "How tall is the Eiffel Tower?" |
| News | "What's the news on artificial intelligence?" |
| Weather | "What's the weather like?", "Will it rain tomorrow?", "What will the weather be on Monday in Barcelona?" |
| Music | "Put some music on", "Pause", "Next song", "Go back", "Turn shuffle on", "Repeat this song" (Spotify, YouTube...) |
| What's playing | "What song is this?" |
| Timers | "Set a 10 minute timer for the pasta" |
| Reminders | "Remind me tomorrow at 10 to call the doctor", "What reminders do I have?", "Delete the doctor one" or "remove all the timers" (asks for confirmation) |
| Calendar | "I have a physics exam on October 15th at 9", "On Friday the 16th I have the allergist", "What do I have this week?", "When is the exam?", "Delete the exams", "Remove everything on the 16th" (asks for confirmation; if an event is repeated, it deletes the copy) |
| Notes | "Write down that the grandparents' wifi is…", "Add cheese to the shopping list", "Take the milk off the list", "Delete the wifi note" |
| Spotify | "Play Scarface by James Gabarres", "Play some Camin", "Play my gym playlist", "Play my liked songs", "Add Santo to the queue" (needs setting up, see below) |
| Volume | "Turn the volume up", "Set it to 30 %", "Mute the computer", "Unmute" |
| Calculator | "What's 21 % of 1250?", "If I earn 1837.50 a month, how much is that a year?" (the code does the maths, exactly) |
| Files | "Where are my physics notes?", "What does the electricity bill say?", "Summarise my essay", "What's in Downloads?" (read only; text, code, PDF and Word) |
| Open files | "Open assignment 6", "Open the Big Data folder" (with their usual program; only documents, images, audio, video and folders: never anything that can run) |
| Memory | "Remember that I prefer short answers", "What do you know about me?", "Forget about padel" (used in other conversations; if you correct something it remembered, it asks before changing it, and forgetting asks for confirmation) |
| Your documents | "Which HDFS commands did we see in class 5?", "According to my guide, how do I connect Compass to Atlas?", "What's my Thursday timetable?" (searches inside your PDF, Word, `.txt` and `.md` files and says which file it comes from) |
| Clipboard | "What have I copied?", "Summarise what I copied", "Translate what I copied into Spanish", "Copy that summary" (it only reads or changes it when you ask, and what it reads is shown as it is in a panel) |
| Conversions | "Convert 5 miles to km", "100 °F in celsius?", "How many euros are 30 dollars?" (units and currencies) |
| Language | "Switch to Spanish", "Cambia el idioma a inglés" |
| Shut down Echo | "Shut down", "Close Echo" (asks for confirmation and says goodbye) |

It also remembers what was said during the session and knows today's date.

Reminders are stored in `data/reminders.json` (never committed) and survive closing Echo:
if an alert was due while Echo was closed, it alerts you when it opens. The alert shows up
in the chat, with a sound and a Windows notification.

The calendar is stored in `data/calendar.json` (never committed). Unlike a reminder, an
event doesn't alert by itself: you check it. If you ask without saying when ("what's on my
calendar?"), it looks at the next 7 days and, if they're free, tells you what comes next.
When you add one with a time, Echo asks whether you want an alert before
(`calendar.reminder_minutes_before` in the settings, 60 by default).

Notes are stored in `data/notes.json` (never committed), **in plain text, not encrypted**:
better not to write down important passwords. Removing something from a note or deleting
it asks for confirmation.

**Dangerous actions:** Echo asks `(y/n)` and only goes on if you say yes. When closing a
program, it first tries nicely without asking (if something is unsaved, the program itself
asks you). Only if it doesn't close does it ask whether to force it. It never closes the
Windows Explorer.

To see which tool Echo uses in each answer, set `show_tools: true` in `config.local.yaml`.

**Files:** Echo can search, read and list files, but **only read**, and **only** in the
folders of `files.folders` (by default Documents, Desktop and Downloads; it finds them even
if they're in OneDrive). It never goes into its own folder (where `.env` and your data are),
nor into folders like `.ssh` or `.git`, nor reads key files. Long files are read in parts:
if it summarises only the beginning, it says so, and you can ask for the next part. What it
reads stays on your computer: the model is local.

Currency rates use [Frankfurter](https://frankfurter.dev/) (European Central Bank rates,
free and without a key; only the currency codes are sent). Searches use DuckDuckGo and the
weather uses [Open-Meteo](https://open-meteo.com/): both are free and without an API key, but
need an internet connection. If you don't say a city, Echo uses `location.city` from your
`config.local.yaml`.

### Spotify (optional, needs Premium)

To play specific songs, artists, albums or playlists, Echo uses Spotify's official API.
Pausing, skipping songs or the volume work without this.

1. Go to <https://developer.spotify.com/dashboard> with your Premium account and click
   **Create app**. Redirect URI: `http://127.0.0.1:8888/callback` (with `127.0.0.1`:
   Spotify doesn't accept `localhost`). API: **Web API**.
2. Copy the **Client ID** (the *Client Secret* isn't needed) and put it in `.env`:
   `SPOTIFY_CLIENT_ID=...`
3. The first time you ask for something, the browser opens to give Echo permission. The
   permission is stored in `data/spotify_token.json` and renews itself.

Limits of Spotify's development mode: the app's owner account must be Premium, and at most
5 users. **Privacy:** Spotify searches and orders go to its servers. If the music doesn't
play on this computer, open Spotify and say it again.

### Google Calendar (optional)

Echo's calendar can be synced with your Google Calendar **both ways**: what you add or
delete in Echo goes to Google, and what you add from your phone or the web shows up in Echo.
It's free, without a card and without Google Cloud: Echo talks to a small **Google Apps
Script** program that lives in your account. It's set up once (about 5 minutes) and the
permission doesn't expire.

1. Go to <https://script.google.com> with your Google account and click **New project**.
   Name it "Echo".
2. Delete what's there and paste the contents of [`extras/google_calendar.gs`](extras/google_calendar.gs).
   Save (💾).
3. On the left, in **Services → +**, add the **Google Calendar API**.
4. In **Project Settings** (⚙) → **Script Properties → Add script property**: name `CLAVE`
   and as the value a long secret key (for example, one generated with
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
5. Top right, **Deploy → New deployment**: type **Web app**, *Execute as*: **Me**; *Who has
   access*: **Anyone**. Click **Deploy** and allow access to your calendar (if Google warns
   that the app isn't verified: **Advanced → Go to Echo**). Copy the **Web app URL**.
6. In your `.env`:
   ```
   GOOGLE_SCRIPT_URL=https://script.google.com/macros/s/.../exec
   GOOGLE_SCRIPT_KEY=the-same-key-as-in-step-4
   ```
   (Up to v0.6 it was called `GOOGLE_SCRIPT_CLAVE`: that name still works.)
7. Enable it in `config.local.yaml` and test the connection:
   ```yaml
   google_calendar:
     enabled: true
   ```
   ```powershell
   .venv\Scripts\python.exe -m echo.google_calendar
   ```

"Anyone" means the address can be called without signing in, but the script does nothing
without the key: keep the URL and the key like a password. If you change the script, deploy
it again (**Manage deployments → edit → New version**) so the URL uses the new version.

How it works: `data/calendar.json` becomes a local copy of your calendar (from 2 months ago
to a year from now), which Echo updates when it opens, every 5 minutes and before every
check. Without internet it keeps working with the copy: what you add is uploaded as soon as
the connection is back, and deleting isn't done until it can also be deleted in Google
(always with confirmation). Events with a time are created 1 hour long. The first time,
the events you already had in Echo that haven't passed are uploaded. **Privacy:** your
events are stored in Google.

### Programs and browser

Echo only opens programs on its allow list, made of:

- The **desktop shortcuts** (`.lnk` and `.url`, yours and the public ones), with the file's
  name: `Balatro.url` → "balatro". Turned off with `desktop_shortcuts: false`.
- The `apps` list of the settings. If a name is in both places, this one wins.

To add yours, put them in `config.local.yaml` (they're added to those of `config.yaml`).
Changes apply when Echo restarts.

```yaml
apps:
  chrome: chrome              # the name you ask for: the program to open
  discord: "discord:"         # a protocol works too
browser: chrome               # browser for websites (empty = the system's)
```

## Requirements

| | Minimum | Recommended |
|---|---|---|
| System | Windows, macOS or Linux | — |
| RAM | 8 GB (with `qwen3:4b`) | 16 GB or more (with `qwen3:8b`) |
| Graphics card | Not required | NVIDIA with 8 GB of VRAM or more |
| Python | 3.11 or 3.12 | 3.12 |
| Others | [Ollama](https://ollama.com/download), git | — |

## Installation

> **Is it your first time, or don't you have Python, Git or Ollama?** Follow the step by
> step guide [INSTALL.md](INSTALL.md). Here's the short version.

1. **Install Ollama** from <https://ollama.com/download>. You don't need to create an
   account: using it locally is enough. Then download the models:
   ```bash
   ollama pull qwen3:8b      # or qwen3:4b if your computer is tight
   ollama pull qwen3-embedding:0.6b   # to search your documents (~640 MB)
   ollama run qwen3:8b       # quick test; exit with /bye
   ```
2. **Clone the repository** and go into the folder.
3. **Create the virtual environment and install the dependencies:**
   ```powershell
   # Windows (PowerShell)
   py -3.12 -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
   ```bash
   # macOS / Linux
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```
4. **Create your personal settings** (never committed):
   - Create `config.local.yaml` with the values of `config.yaml` you want to change (your
     name, your city...).
   - Copy `.env.example` as `.env`. You only need to fill it in for Spotify or Google Calendar.
5. **Turn on git's automatic checks:**
   ```bash
   pre-commit install --hook-type pre-commit --hook-type commit-msg
   ```

## Usage

You don't need to open Ollama first: if it's closed, Echo opens it in the background and
closes it on exit (if it was already open, it leaves it as it was). The handiest way on
Windows is a **desktop shortcut** called **Echo** (right click on the desktop → *New* →
*Shortcut*) with:

- **Target:** `<project folder>\.venv\Scripts\python.exe main.py`
- **Start in:** `<project folder>`

**Opening Echo with the keyboard:** in the shortcut's properties (right click →
*Properties*), set the **Shortcut key** to the combination you want; for example
`Ctrl + Alt + Shift + E` (press the keys inside that box). Windows only honours these keys
on shortcuts on the desktop or in the Start menu. Avoid `Ctrl + Alt + letter`: on a Spanish
keyboard it's the same as `AltGr`, used to type symbols (`AltGr + E` is €).

It uses the virtual environment's Python directly (no need to activate it) and closes with
`/exit`, **Ctrl+C** on an empty line or by telling it "shut down". Echo ignores the shortcut
called "Echo" in its list of programs, so as not to open itself.

By hand, from the project folder:

```bash
.venv\Scripts\activate      # Windows cmd (in PowerShell: .venv\Scripts\Activate.ps1)
python main.py
```

**Language:** the first time you open Echo it asks whether you want it in Spanish or in
English (stored in `data/language.txt`). Change it whenever you want with `/language` (or
`/idioma`) or by telling it ("switch to Spanish", "cambia el idioma a inglés"). Everything
changes at once: the interface, the answers, what the tools tell the model and what Echo
understands ("tomorrow at 10", "next Friday", `/calendar this week`). Dates with numbers are
**day/month** in both languages (05/10 = 5 October).

Write what you need and press Enter. While it thinks you'll see what it's doing ("checking
the calendar…") and the answer shows up in a panel, formatted: bold, lists, tables or code
when they help to read it.

**Attaching files:** type `@` and press Tab to pick a file from your allowed folders:
`summarise @Desktop/notes.txt` or `when is @"Downloads/electricity bill.pdf" due?` (with
spaces, in quotes; Tab adds them). Just the name works too: `@bill`. Echo reads the file and
gives it to the model with your message; you'll see `📎` with what was attached. At most
about 6000 characters go in: of a long file, the beginning goes and Echo can read the rest
if you ask. An `@` stuck to a word (`juan@gmail.com`) isn't an attachment. The folders are
called as in your language (`Desktop` or `Escritorio`) and both are understood.

What starts with `/` is a **command**: it doesn't go through the model, so it's instant.
The ones about your data (`/calendar`, `/notes`...) only show things: to add or delete,
ask Echo.

The memory ("remember that...") is stored with your words in `data/memory.sqlite` (never
committed). In every message, Echo passes the model what it remembers that is relevant, and
it doesn't make anything else up about you. If you say it with a date or time ("remember
that tomorrow..."), it's treated as a reminder.

To search inside your documents, Echo indexes the PDF, Word (`.docx`), `.txt` and `.md`
files of the folders it can read (those of `files.folders`). The index is in
`data/documents.sqlite` (never committed; nothing leaves the computer) and keeps itself up
to date: when Echo opens and before every search it indexes what's new or changed and drops
what was deleted. Scanned PDFs (photos of pages) have no text and can't be searched. If a
folder has practice data with thousands of files, exclude it in `config.local.yaml`:
`documents: exclude: [data]` (it applies to any folder with that name; with `@` it can still
be read).

Saved conversations live in `data/conversations/` (never committed) and include everything,
also what the tools returned: when you continue one, Echo knows what it knew. If the current
conversation has something unsaved, `/load` asks before switching. The exported `.md` only
has what you wrote to each other (attachments show as `📎 name`).

| Command | What it does |
|---|---|
| `/help` | Shows the commands and the shortcuts |
| `/forget` | Clears the conversation and starts again |
| `/save [name]` | Saves the conversation to continue it another day (without a name, it titles it with your first message) |
| `/load [name]` | Without a name, lists the saved ones; with a name, continues it where you left it (Tab completes the name) |
| `/export [name]` | Turns the current conversation, or a saved one, into a `.md` in `Documents/Echo/` |
| `/clear` | Clears the screen (doesn't delete the conversation) |
| `/tools` | Lists what Echo can do |
| `/model` | The model, the conversation's memory and whether it's loaded on the graphics card |
| `/theme [name]` | Changes the colours: `violet`, `cyan`, `green` or `plain` |
| `/language [english\|español]` | Changes Echo's language (also `/idioma`, or by telling it: "switch to Spanish") |
| `/morning` | Your day in a panel: the weather, today's calendar and reminders, and tomorrow's. Shows up by itself when you open Echo in the morning (once a day; turned off with `morning: on_open: false`) |
| `/calendar [period]` | Your calendar in a table: without anything, the next 7 days; or `today`, `this week`, `this month`, `monday`… |
| `/reminders` | Pending reminders and timers, with how long is left |
| `/notes [name]` | All your notes, or a whole one (Tab completes the name) |
| `/weather [city]` | The weather now and for the next 3 days (without a city, yours) |
| `/calc <calculation>` | Calculates at once: `/calc (1200 - 350) * 1.21`, `/calc 80 + 21%`, `/calc sqrt(2)` |
| `/memory` | What Echo remembers about you between conversations |
| `/docs [reindex]` | The documents Echo searches; `reindex` updates them now (it normally does it by itself) |
| `/copy` | Copies Echo's last answer to the clipboard, to paste it wherever you want |
| `/convert <amount> <from> to <to>` | Converts at once: `/convert 3 miles to km`, `/convert 50 dollars to euros` |
| `/exit` | Closes Echo |

| Shortcut | What it does |
|---|---|
| `Tab` | Completes commands and their options (`/th` → `/theme`, `/theme v` → `violet`). With the menu open, it **accepts** the marked option; if it's a folder, it goes in and carries on |
| `↑` / `↓` with the menu open | Move through the options (then Tab accepts) |
| `@` + `Tab` | Attaches a file: completes folders and names (`@Desk` → `@Desktop/`) |
| `↑` / `↓` | Go through what you wrote before, also in other sessions |
| `→` / `Ctrl+→` | Accept the grey suggestion (from what you wrote other times): word by word / whole |
| `Ctrl+←` / `Ctrl+→` | Jump from word to word |
| `Ctrl+Backspace` / `Ctrl+Del` | Delete a word backwards / forwards |
| `Shift+arrows` · `Ctrl+A` | Select (with `Ctrl+Shift+arrows`, by words) · select everything; what you type replaces the selection |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` with a selection | Copy, cut and paste with the Windows clipboard |
| `Ctrl+Z` / `Ctrl+Y` | Undo / redo |
| `Ctrl+C` (without a selection) | Stops an answer · clears the line · on an empty line, closes Echo |

At the bottom there's a bar with the model, your pending reminders (⏰, the alerts that will
go off) and the next calendar event (📅). If an alert goes off while you're typing, it shows
up above without deleting what you've typed.

Your usual theme is chosen in `config.local.yaml` (`console: theme: cyan`). On closing, Echo
asks Ollama to take the model off the graphics card to free it at once.

When Echo opens, the model loads on the graphics card in the background while you type (the
bar says `loading…`); if you ask before, the first answer takes a bit longer. For the
colours and borders to look right, use **Windows Terminal** (it comes with Windows 11) or
VS Code's terminal.

## Project structure

```
├── main.py                  entry point (the chat loop)
├── echo/
│   ├── config.py            reads config.yaml + config.local.yaml
│   ├── language.py          the chosen language and t("key") for the texts
│   ├── texts/               every text the user or the model reads, in es.py and en.py
│   │                        (tools_es.py and tools_en.py for the tools)
│   ├── brain.py             connection with Ollama, personality, history and tools
│   ├── server.py            opens Ollama if it's closed and closes it on exit
│   ├── console.py           everything you see: themes, panels, input with Tab and history
│   ├── keys.py              Windows-like editing shortcuts (Ctrl+arrows, Ctrl+Z...)
│   ├── commands.py          "/" commands (added with @command)
│   ├── *_commands.py        more commands: /calendar, /save, /docs, /memory...
│   ├── conversations.py     saving, continuing and exporting conversations
│   ├── documents.py         RAG: indexing and searching inside your documents
│   ├── memory.py            long-term memory ("remember that...")
│   ├── attachments.py       attaching files with @ (and its completion)
│   ├── notify.py            sound and Windows notification for alerts
│   ├── dates.py             shared date handling ("next Friday", "mañana"...)
│   ├── google_calendar.py   syncing the calendar with Google Calendar
│   └── tools/               tools (one per file, with @tool; the dangerous ones,
│                            also with @needs_confirmation)
├── extras/google_calendar.gs  the Google Apps Script for Google Calendar
├── config.yaml              default settings (no personal data)
├── config.local.yaml        your personal settings (never committed)
├── requirements.txt         Python dependencies
├── .pre-commit-config.yaml  automatic checks of every commit
├── .env.example             secrets template
└── CHANGELOG.md             changes by version
```

### How to add a new tool

A tool is a normal Python function. The model doesn't run it: it reads its name, its
description and its parameters, decides whether it needs it and with which values, and Echo
runs it and gives it the result.

1. Create a file in `echo/tools/`, for example `echo/tools/dice.py`:
   ```python
   """Tool to roll dice."""

   import random

   from echo.language import t
   from echo.tools import tool


   @tool
   def roll_dice(sides: int = 6) -> str:
       """Rolls a die and says the result. Use it when asked to roll a die.

       Args:
           sides: The die's number of sides (6 if they don't say).
       """
       return t("dice.result", number=random.randint(1, sides))
   ```
2. Add it to the list of imports at the end of `echo/tools/__init__.py` (that registers it).
3. Add its texts:
   - In `echo/texts/tools_en.py` and `tools_es.py`, the same key in both:
     `"dice.result": "It's a {number}."` / `"dice.result": "Ha salido un {number}."`.
   - In `DESCRIPTIONS` of `echo/texts/tools_es.py`, the description in Spanish, with the same
     `Args:` (the English one is the docstring). The model sees the one of the chosen language.
4. Rules:
   - The first line of the description says **what it does and when to use it**: it's what
     the model reads.
   - Optional parameters **always with a default value** (the model sometimes doesn't send them).
   - It always returns a text, which the model will use to write the answer.
   - If it does something dangerous (deleting, sending...), add
     `@needs_confirmation(lambda ...: t("dice.question"))` below `@tool`: without a "yes"
     from you, it doesn't run.
5. Try it: open Echo, check that it shows up in `/tools` and ask for it ("roll a 20-sided die").

Every tool takes room in the model's working memory (`brain.context`): with the ones there
are it's already tight, so short descriptions are better.

## Phases

- [x] **Phase 0** – Setting up the environment
- [x] **Phase 1** – A text brain
- [x] **Phase 2** – Tools
- [x] **Phase 3** – A nice console: colours, markdown, `/` commands with completion
- [x] **Phase 4** – More tools: files, clipboard, calculator, saved conversations
- [x] **Phase 5** – Documents (RAG): Echo checks your documents and cites the source
- [x] **Phase 6** – Long-term memory and daily summary
- [ ] **Phase 7** – Bilingual Echo (Spanish and English)

At first Echo was going to work by voice. That was dropped to focus on text, which is
faster, more reliable and allows more. That work is kept in the `archivo/voz` branch.

## Contributing

The code, the comments and the documentation are in English; what the user reads is in
`echo/texts/`, in both languages. Commit messages follow
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), in English:
`type(scope): description`, for example `feat(tools): add a weather tool`. The `commit-msg`
hook rejects messages that don't follow the format.

## Troubleshooting

- **`ollama` isn't recognised in the terminal after installing it:** close and reopen the terminal (or VS Code) so the PATH updates.
- **`py` uses a too recent Python version:** say the version when creating the environment (`py -3.12 -m venv .venv`). Some libraries may not support the latest version yet.
- **PowerShell won't let you activate the environment:** run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- **"I can't reach Ollama":** Echo tries to open it by itself on startup; if it can't (or you closed it afterwards), open the Ollama app (the llama must show up next to the clock). What Ollama writes when Echo opens it is in `logs/ollama.log`.
- **Echo answers with old data:** what the model knows from memory is from 2024. Echo is told to search the internet for anything that may have changed, but if it ever doesn't, ask it: "search for it".
- **The model's first answer takes a long time:** that's normal; the first time it loads it into memory. The next ones are much faster.
- **Odd symbols or no colours:** open Echo in Windows Terminal or VS Code's terminal; the classic console (`conhost`) doesn't show the borders well.
- **Windows says the graphics card has 4 GB:** it's a limitation of how Windows shows it; use `nvidia-smi` to see the real memory.
- **Echo closes when opening it:** the error is in `logs/errors.log`, inside Echo's folder.

## License

[MIT](LICENSE): you can use, change and share Echo freely, keeping the copyright notice.
