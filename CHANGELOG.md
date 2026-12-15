# Changelog

Notable changes to Echo, grouped by release. This format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Open files and folders with their default application. Executable files are
  not allowed.
- Optional two-way Google Calendar sync through Google Apps Script, with an
  offline local copy.
- A fresh-install guide for other computers (`INSTALLATION.md`).
- MIT license.

### Changed
- Updated the README with the project status, structure, and instructions for
  adding a tool.

### Fixed
- Strip emojis from model responses before displaying them or saving them in
  conversation history.

## [0.6.0] - 2026-11-06

Phase 6: long-term memory and daily summary. Echo can remember information
between conversations and show a morning overview.

### Added
- Long-term memory stored locally in `data/memoria.sqlite`; relevant memories
  are supplied to the model when needed.
- Confirmation before replacing a similar memory or forgetting one.
- `/memory` command and a `/morning` summary with today's weather, calendar, and
  reminders.
- Excluded document folders, which are not entered or indexed.

### Changed
- `/docs` summarizes documents without text and distinguishes scanned PDFs from
  files that are too short.
- Reduced the number of RAG excerpts passed to the model to leave more context
  for its tools.

### Fixed
- Reduced document searches in large folders from about 0.7 seconds to 0.1
  seconds.
- Prevented the model from copying a bold-text example from its personality
  prompt into responses.

## [0.5.0] - 2026-10-23

Phase 5: retrieval-augmented generation (RAG) for searching personal documents.

### Added
- Local SQLite index for PDF, Word (`.docx`), text, and Markdown files, using
  Ollama embeddings.
- A document-search tool that supplies relevant excerpts and cites the source
  file.
- Automatic indexing on startup and before a search, plus `/docs` and
  `/docs reindex`.

### Changed
- If a calendar query cannot find an item, Echo also searches indexed
  documents.

## [0.4.0] - 2026-10-06

Phase 4: additional tools, file access, clipboard, exact calculations,
conversation history, and a more complete Windows console.

### Added
- Direct commands: `/calendar`, `/reminders`, `/notes`, `/weather`, `/calc`, and
  `/convert`.
- Exact calculator implemented in code (using `ast`, never `eval`), with
  percentages, roots, and factorials.
- Unit and currency conversion using European Central Bank rates from
  Frankfurter.
- Read-only file search, reading, and listing in Documents, Desktop, and
  Downloads. Supports text, code, PDF, and Word.
- File attachments using `@path` and Tab completion.
- Clipboard reading and copying, with `/copy`.
- Save, resume, and export conversations using `/save`, `/load`, and `/export`.
- Automatic Ollama startup/shutdown and model preloading while the user types.
- Windows-style editing shortcuts and bulk deletion of calendar events and
  reminders.

### Changed
- Commands use English names (`/help`, `/forget`, `/clear`, `/tools`, `/model`,
  `/theme`, `/exit`, and others). Legacy Spanish names still work with a notice.
- Tab accepts the selected completion and can enter a completed folder.
- Trim conversation context to preserve the personality prompt when reading
  long files.
- Search the web for potentially changing facts and retry failed searches.

### Fixed
- Better handling of dates such as "Friday the 16th" and dates without a year.
- Show a specific message when Ollama is unavailable.
- An empty Enter keypress no longer counts as "no" during confirmation.
- Clipboard questions return the copied text instead of a summary.

## [0.3.0] - 2026-10-04

Phase 3: a polished text-only console. Voice work (Whisper and Piper) was
archived on the `archivo/voz` branch.

### Added
- Console built with `rich` and `prompt_toolkit`, with Markdown responses,
  completion, history, a status bar, and a thinking indicator.
- Slash commands, command and option completion, and four configurable themes.
- Reminder notifications that do not clear the current input.
- Confirmation when asking Echo to shut itself down.
- Error logging to `logs/errores.log` instead of closing Echo.
- Keyboard shortcut instructions in the README.

### Changed
- The personality prompt supports text formatting and longer responses when
  useful.
- Unspecified calendar queries show the next seven days.

### Fixed
- Avoid repeated confirmation requests and duplicate timer names.

## [0.2.1] - 2026-10-02

### Fixed
- Delete reminders and events by name, and ask which one when several match.
- Always report completed work when multiple tools are used.
- Prevent invented times and locations in calendar and weather responses.
- Limit weather responses to the requested time period.

## [0.2.0] - 2026-10-02

Phase 2: tool support.

### Added
- Tool registry and tool-calling loop.
- Date and time, system status, application and website launching, web and news
  search, and weather through Open-Meteo.
- Media controls, Spotify integration, timers, reminders, calendar, and notes.
- Confirmation for sensitive actions and an option to show tool usage.

### Changed
- Open Ollama in the background when needed and unload the model on exit.
- Hide tool usage by default.

### Fixed
- Increased model context and improved handling of missing parameters and
  relative dates.

### Dependencies
- `psutil`, `ddgs`, `winrt` (Windows), `spotipy`, and `python-dotenv`.

## [0.1.0] - 2026-10-02

Phase 1: text-based assistant.

### Added
- Terminal chat with Qwen3 through Ollama.
- Spanish-language personality prompt and session conversation history.
- Combined configuration using `config.yaml` defaults and local overrides.
- Initial environment, dependency list, ignore rules, and pre-commit hooks.
