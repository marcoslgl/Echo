# Changelog

All the notable changes to Echo, grouped by version.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [0.7.0] - 2026-12-15

Phase 7: bilingual Echo. Echo speaks Spanish and English, and the whole project
(code, documentation and commits) is now written in English.

### Added
- Choose the language (Spanish or English) the first time Echo opens, and change it whenever you want with `/language` (or `/idioma`) or by asking ("switch to English", "cambia el idioma a español").
- The whole interface in both languages: welcome, commands, `/help`, panels, bottom bar, confirmations (`y/yes` and `s/sí`), alerts and notifications.
- The tools in both languages: the model sees each tool's description in the chosen language, and the tools answer in it. The weather, `/morning`, the memory and the RAG too.
- Dates and times in English: "tomorrow", "next Friday", "Friday the 18th", "October 16th", "3pm", "9:30 am"... Numeric dates are day/month in both languages (05/10 = 5 October).
- Calculator and conversions in English: decimal point, thousands commas and unit names ("5 miles to km").
- Opening files and folders with their usual program ("open practice 6", "open the Big Data folder"). Only documents, pictures, audio, video and folders: nothing that can run.
- Two-way sync of the calendar with Google Calendar (optional, off by default), through a Google Apps Script (`extras/google_calendar.gs`): no new libraries, no Google Cloud and no permissions that expire. It works offline with the local copy.
- Step by step installation guide for other computers (`INSTALL.md`, and `INSTALL.es.md` in Spanish).
- MIT license.

### Changed
- **The code, the documentation and the commits are in English.** Spanish stays only in what the user sees when Echo is in Spanish. `README.md` and `INSTALL.md` are in English, with Spanish copies (`README.es.md`, `INSTALL.es.md`).
- **The modules, the tools, the configuration keys and the data files have English names** (`agenda.py` → `calendar.py`, `crear_recordatorio` → `create_reminder`, `ubicacion.ciudad` → `location.city`, `data/notas.json` → `data/notes.json`...). Your files in `data/` are renamed by themselves the first time Echo opens, and your `config.local.yaml` keeps working as it is: the old keys are translated when it's read.
- The Google Calendar key in `.env` is now `GOOGLE_SCRIPT_KEY` (`GOOGLE_SCRIPT_CLAVE` still works). The script doesn't need to be deployed again.
- The error log is `logs/errors.log`.
- README up to date: project status, structure and how to add a new tool.

### Fixed
- The model slipped emojis into its answers although the personality forbids them: now the code removes them before showing the answers and saving them in the history (it keeps ✓ ✗, °, € and arrows).
- "Next Tuesday" said on a Tuesday meant today instead of the following week.

## [0.6.0] - 2026-11-06

Phase 6: memory and daily summary. It's the last phase of the original plan:
Echo remembers what you ask it to between conversations and shows you your day
in the morning.

### Added
- Long-term memory: "recuerda que...", "acuérdate de que..." or "que no se te olvide que..." saves the fact in your own words in `data/memoria.sqlite` (never committed). With every message, Echo gives the model what it remembers that's relevant, and it doesn't make up anything else about you.
- If the new fact looks like something it already remembered, Echo asks before replacing it. "Olvida lo de..." deletes with confirmation.
- `/memory` command: what Echo remembers about you.
- `/morning` command: today's weather, calendar and reminders, and tomorrow's, in a panel. It shows up by itself when Echo opens in the morning, once a day (`morning.al_abrir` and `morning.hasta` in `config.yaml`).
- RAG: folders excluded from the index (`documentos.excluir`, for example practice data), which it doesn't even enter.

### Changed
- `/docs` summarises the documents without text instead of listing them one by one, and tells scanned PDFs apart from files that are too short.
- The RAG gives the model 3 fragments instead of 4, to leave room for the answer with the 38 tools.

### Fixed
- Walking the document folders with thousands of practice files added 0.7 s to every search (now 0.1 s).
- The model copied the personality's `**bold**` example at the start of some answers.

## [0.5.0] - 2026-10-23

Phase 5: documents (RAG). Echo searches inside your notes and documents and
tells you which file each answer comes from. All local: nothing leaves the computer.

### Added
- An index of your documents (PDF, Word `.docx`, `.txt` and `.md`) in the folders Echo can read, with `qwen3-embedding:0.6b` embeddings in Ollama, saved in `data/documentos.sqlite` (never committed).
- `buscar_en_documentos` tool: the model gets only the fragments related to the question and cites the file. If there's nothing, it says so instead of making it up.
- The index updates itself when Echo opens and before every search: it indexes what's new or changed and removes what was deleted.
- `/docs` (which documents are indexed) and `/docs reindex` (update it now) commands.

### Changed
- If the calendar doesn't find something (exams, class timetable), Echo also tries your documents.

## [0.4.0] - 2026-10-06

Phase 4: more tools. Echo works with files, the clipboard and exact
calculations, saves conversations and handles like any Windows program.

### Added
- Direct commands, instant and without the model: `/calendar [period]`, `/reminders`, `/notes [name]`, `/weather [city]`, `/calc` and `/convert`.
- Exact calculator done by code (`ast`, never `eval`), with percentages, roots and factorials.
- Unit and currency conversions (European Central Bank rates with Frankfurter).
- Read-only files in Documents, Desktop and Downloads: search, read in parts (text, code, PDF and Word) and list folders. It never enters Echo's folder or secrets.
- Attach files to the message with `@path`, with Tab completion of folders and names.
- Clipboard: "resume lo que tengo copiado", "cópiame eso" and `/copy` to copy the last answer. What it reads is shown as it is in a panel.
- Save, resume and export conversations: `/save`, `/load` and `/export` to Markdown in `Documents/Echo/`.
- Echo opens Ollama if it's closed (in the background, without making you wait) and closes it on exit if it opened it; the model preloads while you type.
- Editing shortcuts like in Windows: `Ctrl+←/→`, `Ctrl+Backspace/Del`, `Shift+arrows`, `Ctrl+A`, `Ctrl+C/X/V` with a selection and `Ctrl+Z/Y`. `→` accepts the grey suggestion word by word and `Ctrl+→`, whole.
- Delete several events or reminders at once ("borra los exámenes"), by date ("quita las citas del 16") and repeated copies.

### Changed
- **The commands are now in English** (`/help`, `/forget`, `/clear`, `/tools`, `/model`, `/theme`, `/exit`...). The old Spanish names still work with a notice.
- Tab accepts the highlighted menu option and, if it's a folder, goes on inside it.
- The history sent to the model is trimmed by size, so the personality isn't lost when reading long files.
- Whatever may have changed since 2024 ("el último", "el actual") is searched on the internet instead of answered from memory; searches carry the year and retry if DuckDuckGo fails.
- A half-typed command (`/cal`) suggests every command that starts the same way.

### Fixed
- Dates like "viernes 16", "el 16" or "16 de octubre" weren't understood and the model asked for the day in a loop; if it drops the number, it's completed from the message.
- With Ollama closed, a generic error showed up instead of the notice that it's closed.
- An empty Enter in a confirmation counted as "no".
- "¿Qué tengo en el portapapeles?" gave a summary instead of the text.

## [0.3.0] - 2026-10-04

Phase 3: a nice console. Echo becomes a text-only assistant with a polished
console. The voice work (Whisper + Piper) was archived in the `archivo/voz`
branch, unmerged.

### Added
- Console with `rich` and `prompt_toolkit`: welcome with logo and keyboard shortcuts, answers in a panel with markdown (lists, tables, code) and a "thinking…" animation that says which tool it uses.
- Own commands with `/`, instant and without going through the model: `/ayuda`, `/olvidar`, `/limpiar`, `/herramientas`, `/modelo`, `/tema` and `/salir`. It suggests the right one if you mistype.
- Tab completion of commands and options, history with ↑/↓ saved between sessions, and grey suggestions.
- Bottom bar with the model, the pending reminders and the next calendar event.
- Four colour themes (`violeta`, `cian`, `verde`, `sobrio`), set in `consola.tema`.
- Reminder alerts show up in a panel without erasing what you're typing.
- `apagar_echo` tool: "apágate" or "cierra Echo", with confirmation.
- On exit, Echo frees the graphics card right away (`keep_alive=0`).
- An error no longer closes Echo: it's shown and saved in `logs/errores.log`.
- Keyboard shortcut to open Echo (`Ctrl+Alt+Shift+E`, explained in the README).

### Changed
- The personality is made for text: it can use bold, lists and tables when they help.
- Asking about the calendar without a period looks at the next 7 days and, if they're free, says which is the next event.

### Fixed
- The model asked for confirmation in writing in a loop instead of using the tool, which already asks.
- Timer names came out repeated ("Temporizador de Temporizador de…").

## [0.2.1] - 2026-10-02

### Fixed
- Reminders and calendar events are deleted by name, not by number (the model got the number wrong). If there are several similar ones, Echo asks which.
- When using several tools at once, Echo answered with just a question: now it always says what it did.
- The model made up times when adding events and another city when checking the weather.
- The weather answers only for the moment asked, not for the three days.

## [0.2.0] - 2026-10-02

Phase 2: tools. Echo does things now, not just talk.

### Added
- Tool registry (`@herramienta`) and *tool calling* loop in the brain.
- Date and time, and computer status (CPU, RAM, battery).
- Open programs from an allow list (including desktop shortcuts) and websites, with a configurable browser.
- Close programs: nicely without asking; if it doesn't close, it asks whether to force it.
- Confirmation system for dangerous actions (`@requiere_confirmacion` and `preguntar_al_usuario`).
- Internet and news search with DuckDuckGo.
- The weather with Open-Meteo (current and up to 7 days).
- Music and volume from the Windows media panel: play, pause, next, previous, shuffle, repeat, what's playing, volume up/down/set and mute.
- Spotify with the official API: play songs, artists, albums, playlists or "Liked Songs", and add to the queue.
- Timers and reminders with an alert in the chat, a sound and a Windows notification.
- Calendar for exams, appointments and events, with an optional earlier alert.
- Quick notes with lists (add, remove, search, delete).
- Today's date goes in the *system prompt*.
- `mostrar_herramientas` option to see which tool Echo uses.

### Fixed
- Echo's personality got lost with many tools: context raised to 8192 tokens.
- Failures when the model left out parameters worth zero or empty.
- The model counted today's weather as tomorrow's.
- Relative dates ("el lunes", "mañana") are calculated by the code, not the model.

### Changed
- The desktop shortcut opens Echo without a `.bat` (Ctrl+C closes without asking). `iniciar_echo.bat` was removed.
- By default it no longer shows which tool Echo uses.

### Dependencies
- `psutil`, `ddgs`, `winrt` (Windows), `spotipy` and `python-dotenv`.

## [0.1.0] - 2026-10-02

Phase 1: text brain.

### Added
- Text chat in the terminal (`python main.py`) with Qwen3 in Ollama.
- Echo's personality: short answers, in Spanish and without formatting.
- Conversation memory during the session, with the `/olvidar` command.
- Combined configuration: `config.yaml` (defaults) + `config.local.yaml` (personal).

### Initial setup (Phase 0)
- Environment with Ollama, `requirements.txt`, `.gitignore`, `.gitattributes` and `.env.example`.
- Pre-commit hooks: secrets, large files, ruff, Conventional Commits and blocking of personal data.
- README and CLAUDE.md with the project's context.
