# Echo — Project Context

This file provides project context for AI coding assistants and contributors.
The user-facing application currently communicates in Spanish; repository
documentation is maintained in English.

## Project goal

Echo is a free, local-first personal assistant that runs in the terminal. It uses
Ollama and Qwen3, accepts text requests, and can call Python tools to work with
the user's computer. The project is for learning and personal use.

Key requirements:

- Prefer local, free tools. Ask before adding a service that requires payment or
  an API key.
- Keep personal data and secrets local. Never add names, locations, credentials,
  tokens, or other personal data to tracked files.
- Require confirmation before destructive or sensitive actions.
- Keep behavior simple, readable, and documented. Update the README when
  installation or usage changes.
- Preserve the console experience and never lose user input or data if the
  interface encounters an error.

## Architecture

- `main.py` starts the terminal chat.
- `echo/brain.py` connects to Ollama, maintains the conversation, and runs the
  tool-calling loop.
- `echo/consola.py` owns terminal input, completion, history, themes, and
  formatted output.
- `echo/comandos*.py` registers slash commands, which execute directly without
  passing through the model.
- `echo/tools/` contains the assistant's tools. Each tool is a Python function
  registered in `echo/tools/__init__.py`; the model chooses a tool from its
  name, docstring, and parameters, while Echo executes it.
- `echo/documentos.py` and `echo/tools/rag.py` index and search local documents.
- `echo/memory.py` and `echo/tools/memoria.py` store and retrieve long-term
  memories.
- `config.yaml` provides tracked, non-personal defaults. `config.local.yaml`
  overrides them and must never be committed.
- `.env.example` is a template. `.env` contains local secrets and must never be
  committed.

The assistant's model context includes the personality prompt and tool
descriptions, so keep tool descriptions concise. Optional parameters must have
defaults because the model may omit them. Tools return text. Any tool that can
perform a sensitive action must use the existing confirmation mechanism.

## Privacy and safety

- File access is read-only and restricted to configured folders. Never read
  Echo's own folder, secret directories, or key files.
- Personal data is stored locally under `data/`; logs are under `logs/`. Neither
  directory belongs in git.
- Never execute arbitrary model-generated commands. The model can only request
  registered tools, and application launching uses an allowlist.
- If a secret or personal file is committed accidentally, report it promptly.
  Do not rewrite repository history without explaining the issue and obtaining
  the user's permission.

The pre-commit configuration checks formatting, secrets, large files, and
commit-message format. Never bypass a failing hook with `--no-verify`.

## Development workflow

- Make small, focused changes and explain them clearly; the user is learning
  and values understandable code.
- Add each new tool in its own module under `echo/tools/`, then import it from
  `echo/tools/__init__.py`.
- Follow Conventional Commits (`type(scope): description`), using English
  descriptions.
- Do not create commits, push, rebase, reset, or rewrite history without the
  user's explicit approval.
- Test behavior that changed and explain how to verify it.
- Avoid paid services and new dependencies unless necessary and approved.

## Current status

The six planned phases are complete, with `v0.6.0` as the latest release:

1. Text chat with Ollama.
2. Tools for applications, web search, weather, music, reminders, calendar, and
   notes.
3. Rich terminal console, slash commands, completion, and keyboard shortcuts.
4. Read-only file access, clipboard, calculator, conversions, and saved
   conversations.
5. Local document search using retrieval-augmented generation.
6. Long-term memory and daily summary.

The former voice prototype is archived on branch `archivo/voz`. Current work
focuses on day-to-day use and fixes before `v1.0.0`.
