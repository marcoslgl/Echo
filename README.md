# Echo

Echo is a personal assistant that runs in your terminal, inspired by Jarvis. It
understands Spanish and can use tools on your computer, such as opening
applications, searching the web, checking the weather, managing music, your
calendar, reminders, notes, files, and documents.

It is **100% free and runs locally** with Ollama. Your conversations and local
data stay on your computer. A few optional features use external services; those
are described below.

> **Language:** This repository's documentation is in English. Echo's runtime
> conversation and interface are currently in Spanish.
>
> **Status:** The six planned phases are complete (`v0.6.0`). The project is
> being used day to day and refined before `v1.0.0`.

## Features

| Capability | Example (Spanish) |
|---|---|
| Date, time, and computer status | "¿Qué hora es?", "¿Cuánta batería me queda?" |
| Open and close applications | "Abre Steam", "Cierra Discord" |
| Open websites, search the web, and find news | "Abre youtube", "¿Quién ganó el último Mundial?" |
| Weather | "¿Va a llover mañana en Barcelona?" |
| Music and Spotify | "Pon música", "Pausa", "Pon mi playlist de gym" |
| Timers, reminders, and calendar | "Recuérdame mañana a las 10 llamar al médico" |
| Notes and long-term memory | "Añade queso a la lista", "Recuerda que prefiero respuestas cortas" |
| Files and documents | "¿Qué pone en la factura?", "Resúmeme mi ensayo" |
| Clipboard, calculator, and conversions | "Resume lo que tengo copiado", "Convierte 5 millas a km" |

Echo can also save and resume conversations, attach files using `@path`, and
search your indexed PDF, Word, text, and Markdown documents. Destructive or
sensitive actions require confirmation.

### Privacy and safety

- Files are read-only and limited to the folders configured in
  `archivos.carpetas` (Documents, Desktop, and Downloads by default). Echo
  excludes its own folder, secret directories, and key files.
- The model runs locally. Web search and weather need an internet connection;
  currency conversion sends only currency codes. Spotify queries go to Spotify,
  and Google Calendar events are stored in Google when that optional sync is
  enabled.
- Notes are stored as unencrypted plain text. Do not store important passwords
  in them.
- Calendar, notes, reminders, memory, conversation history, and indexes are
  stored locally under `data/` and are not committed to git.

## Requirements

| | Minimum | Recommended |
|---|---|---|
| Operating system | Windows, macOS, or Linux | Windows |
| RAM | 8 GB (`qwen3:4b`) | 16 GB or more (`qwen3:8b`) |
| Graphics card | Not required | NVIDIA GPU with 8 GB VRAM or more |
| Python | 3.11 or 3.12 | 3.12 |
| Other | [Ollama](https://ollama.com/download), Git | — |

## Installation

For a step-by-step Windows guide, including installing Python, Git, and Ollama,
see [INSTALLATION.md](INSTALLATION.md). To install on a system where those are
already available:

1. Install Ollama from <https://ollama.com/download> and download the models:
   ```bash
   ollama pull qwen3:8b
   ollama pull qwen3-embedding:0.6b
   ```
   Use `qwen3:4b` instead if your computer has less than 16 GB of RAM.
2. Clone the repository and create a virtual environment:
   ```bash
   git clone https://github.com/marcoslgl/Echo.git
   cd Echo
   python3.12 -m venv .venv
   ```
   On Windows, use `py -3.12 -m venv .venv`.
3. Install dependencies:
   ```bash
   # Windows
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   # macOS / Linux
   .venv/bin/python -m pip install -r requirements.txt
   ```
4. Optionally create `config.local.yaml` for personal settings. Copy
   `.env.example` to `.env` only if you use Spotify or Google Calendar.
5. Start Echo:
   ```bash
   # Windows
   .venv\Scripts\python.exe main.py
   # macOS / Linux
   .venv/bin/python main.py
   ```

Echo starts Ollama in the background if it is not already running. The first
response may take around 30 seconds while the model loads. Type `/help` to see
commands; `/exit` closes Echo.

## Usage

Type a request in Spanish and press Enter. For example:

- "¿Qué tiempo hace mañana?"
- "¿Qué tengo esta semana?"
- `resume @Escritorio/apuntes.txt`

Attach a file by typing `@` and pressing Tab. Paths can contain spaces; Tab adds
quotes when needed. The attachment is limited to about 6,000 characters, and
Echo can read more if asked. An `@` inside an email address is not treated as an
attachment.

Commands beginning with `/` run directly and do not go through the model.
Commands that show personal data only display it; ask Echo normally to add or
delete items.

| Command | Description |
|---|---|
| `/help` | Show commands and keyboard shortcuts |
| `/save [name]`, `/load [name]`, `/export [name]` | Save, resume, or export a conversation |
| `/forget`, `/clear` | Clear the conversation, or just the screen |
| `/tools`, `/model`, `/theme [name]` | Show tools or model, or change the current-session theme |
| `/calendar [period]`, `/reminders`, `/notes [name]` | View your calendar, reminders, and notes |
| `/weather [city]`, `/calc <expression>`, `/convert <amount> <from> to <to>` | Quick utilities |
| `/morning`, `/memory`, `/docs [reindex]`, `/copy` | Daily summary, memory, indexed documents, and clipboard |
| `/exit` | Close Echo |

The four themes are `violeta`, `cian`, `verde`, and `sobrio`. To set a permanent
theme, change `consola.tema` in `config.local.yaml`.

| Shortcut | Action |
|---|---|
| `Tab` | Complete commands and options; accept the selected suggestion |
| `@` then `Tab` | Attach a file |
| `↑` / `↓` | Browse command history or completion options |
| `→` / `Ctrl+→` | Accept one word or the full gray suggestion |
| `Ctrl+C` | Cancel a response; with an empty input, close Echo |
| `Ctrl+Z` / `Ctrl+Y` | Undo / redo |

## Optional integrations

### Spotify (Premium required)

Spotify's official API is used to play specific songs, artists, albums, and
playlists. Basic playback controls work without Spotify credentials.

1. Create an app at <https://developer.spotify.com/dashboard> using a Premium
   account. Set the Redirect URI to `http://127.0.0.1:8888/callback` and enable
   the Web API.
2. Add the app's Client ID to `.env` as `SPOTIFY_CLIENT_ID=...`. A Client Secret
   is not needed.
3. The first request opens a browser for authorization. The token is saved in
   `data/spotify_token.json`.

Spotify's development mode is limited to five users. Spotify searches and
commands are sent to its servers.

### Google Calendar

Optional two-way sync uses a Google Apps Script in your account. Follow these
steps once:

1. Create a project at <https://script.google.com>.
2. Replace its contents with [`extras/google_calendar.gs`](extras/google_calendar.gs).
3. Add the Google Calendar API under **Services**.
4. In project settings, add a script property named `CLAVE` with a long random
   secret (for example, generate one with
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
5. Deploy as a web app, running as yourself and accessible to anyone. Authorize
   calendar access, then copy the deployment URL.
6. Add the URL and the same secret to `.env`:
   ```dotenv
   GOOGLE_SCRIPT_URL=https://script.google.com/macros/s/.../exec
   GOOGLE_SCRIPT_CLAVE=your-secret
   ```
7. Enable the integration in `config.local.yaml`:
   ```yaml
   google_calendar:
     activado: true
   ```
   Test it with `.venv\Scripts\python.exe -m echo.google_calendar` on Windows.

The script requires the secret even though its URL is publicly callable. Treat
both values as passwords. Echo syncs a local copy of events from the previous
two months through the next year, on startup, every five minutes, and before
calendar queries. Changes made offline are synchronized when the connection
returns. Google stores your calendar events.

## Configuration

`config.yaml` contains defaults; `config.local.yaml` overrides them and is never
tracked by git. `config.yaml` documents the available options, including the
folders Echo can read, excluded document folders, location, and application
allowlist.

Echo opens only applications on its allowlist, which is built from configured
applications and desktop shortcuts. Add entries to `config.local.yaml`:

```yaml
aplicaciones:
  chrome: chrome
  discord: "discord:"
navegador: chrome
```

Restart Echo to apply changes. See the privacy section before allowing additional
folders.

## Project layout

```text
echo/
├── main.py                 # Application entry point
├── echo/                   # Assistant, console, commands, memory, and tools
├── extras/                 # Optional integrations
├── config.yaml             # Default settings
├── config.local.yaml       # Local overrides (not tracked)
├── requirements.txt        # Python dependencies
├── INSTALLATION.md         # Installation guide
└── CHANGELOG.md            # Release history
```

### Adding a tool

Tools are Python functions registered in `echo/tools/__init__.py`. The model
chooses tools based on their docstrings and parameters; Echo executes them and
returns their results.

1. Add a module under `echo/tools/`.
2. Decorate the function with `@herramienta` and document what it does and when
   to use it.
3. Give optional parameters default values, return text, and use
   `@requiere_confirmacion(...)` for sensitive actions.
4. Import the module in `echo/tools/__init__.py`, then verify it appears in
   `/tools` and test it in Echo.

Tool descriptions use part of the model's context window, so keep them concise.

## Development

Enable the repository's pre-commit hooks with:

```bash
pre-commit install --hook-type pre-commit --hook-type commit-msg
```

The hooks check formatting, secrets, large files, and Conventional Commit
messages. Commit messages follow
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).

## Troubleshooting

- **Ollama or Git is not recognized:** restart the terminal after installation.
- **Python version is unsupported:** create the environment with Python 3.12.
- **Ollama connection error:** open the Ollama app and try again. Startup logs
  are in `logs/ollama.log`.
- **Slow first response:** the model needs to load into memory; later responses
  are faster. Try `qwen3:4b` on computers with less RAM.
- **Symbols or colors look wrong:** use Windows Terminal or the VS Code terminal.
- **Echo closes during startup:** check `logs/errores.log`.

## License

[MIT](LICENSE). You may use, modify, and share Echo while retaining the
copyright notice.
