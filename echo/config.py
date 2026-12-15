"""Loads Echo's settings.

First config.yaml (defaults, tracked in git), then config.local.yaml if it
exists (personal settings, never committed). Local values override defaults.

Also renames the files of data/ from older versions (Spanish names) the first
time it runs, so nothing is lost after updating.
"""

from pathlib import Path

import yaml

# Project root: the folder that contains "echo/". Works from any folder.
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LOGS = ROOT / "logs"

# Settings keys up to v0.7 were in Spanish. A config.local.yaml written then is
# translated on load: old key -> (new key, {old subkey: new subkey}).
_OLD_KEYS = {
    "usuario": ("user", {"nombre": "name"}),
    "cerebro": (
        "brain",
        {
            "modelo": "model",
            "historial_max": "history_max",
            "historial_caracteres": "history_chars",
            "contexto": "context",
        },
    ),
    "consola": ("console", {"tema": "theme"}),
    "mostrar_herramientas": ("show_tools", {}),
    "aplicaciones": ("apps", {}),
    "abrir_escritorio": ("desktop_shortcuts", {}),
    "navegador": ("browser", {}),
    "archivos": ("files", {"carpetas": "folders"}),
    "documentos": ("documents", {"excluir": "exclude"}),
    "morning": ("morning", {"al_abrir": "on_open", "hasta": "until"}),
    "agenda": ("calendar", {"aviso_minutos_antes": "reminder_minutes_before"}),
    "google_calendar": (
        "google_calendar",
        {"activado": "enabled", "calendario": "calendar_id"},
    ),
    "ubicacion": ("location", {"ciudad": "city"}),
}

# Files of data/ and logs/ up to v0.7: old name -> new name.
_OLD_FILES = {
    DATA / "agenda.json": DATA / "calendar.json",
    DATA / "notas.json": DATA / "notes.json",
    DATA / "recordatorios.json": DATA / "reminders.json",
    DATA / "memoria.sqlite": DATA / "memory.sqlite",
    DATA / "documentos.sqlite": DATA / "documents.sqlite",
    DATA / "idioma.txt": DATA / "language.txt",
    DATA / "ultimo_morning.txt": DATA / "last_morning.txt",
    DATA / "historial_consola.txt": DATA / "console_history.txt",
    DATA / "conversaciones": DATA / "conversations",
    LOGS / "errores.log": LOGS / "errors.log",
}


def _migrate_old_files() -> None:
    """Renames the data files of older versions (only if the new one doesn't exist)."""
    for old, new in _OLD_FILES.items():
        if old.exists() and not new.exists():
            old.rename(new)


def _read_yaml(path: Path) -> dict:
    """Reads a YAML file as a dictionary ({} if it doesn't exist or is empty)."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _translate_old_keys(settings: dict) -> dict:
    """Old Spanish keys -> current ones (unknown keys stay as they are)."""
    result = {}
    for key, value in settings.items():
        new_key, subkeys = _OLD_KEYS.get(key, (key, {}))
        if isinstance(value, dict) and subkeys:
            value = {subkeys.get(k, k): v for k, v in value.items()}
        result[new_key] = value
    return result


def _merge(base: dict, over: dict) -> dict:
    """Combines two dictionaries; values from 'over' win.

    Nested dictionaries (like "user") are merged inside instead of replaced, so
    config.local.yaml only needs "user: name: ..." without repeating the rest.
    """
    result = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config() -> dict:
    """The full settings, already merged."""
    defaults = _read_yaml(ROOT / "config.yaml")
    local = _translate_old_keys(_read_yaml(ROOT / "config.local.yaml"))
    return _merge(defaults, local)


# On import: this module is the first one every part of Echo loads, so the old
# files are renamed before anyone tries to read them.
_migrate_old_files()
