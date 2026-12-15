"""Files: search, read and list, ONLY reading and ONLY in allowed folders.

Safety:
- Echo only looks inside the folders of files.folders (config.yaml).
  By default: Documents, Desktop and Downloads.
- It never goes into its own folder (where .env and data/ are), nor into
  folders like .ssh or .git, nor reads secret files (.env, keys...).
- It can't write, move or delete anything: there's no function for that.

Long files are read in parts, because they don't fit whole in the model's
working memory.

The folders are shown with their name in the current language
("Escritorio/apuntes.pdf" or "Desktop/apuntes.pdf"), and both are understood.
"""

import ctypes
import logging
import math
import os
import re
import uuid
from datetime import datetime
from pathlib import Path

from echo.config import ROOT, load_config
from echo.dates import strip_accents
from echo.language import LANGUAGES, TEXTS, t
from echo.tools import tool

# pypdf writes warnings ("EOF marker not found"...) that would show up in the
# middle of the console. Only its real errors matter, and those are caught.
logging.getLogger("pypdf").setLevel(logging.ERROR)

# How many characters are read at once (~900 tokens). The rest, in parts.
PART_CHARACTERS = 3000
MAX_RESULTS = 15
MAX_FILES_CHECKED = 50_000  # so that a search never takes too long

# Windows' special folders: code -> (id, usual name). They're asked from the
# system because they may be somewhere else (for example, inside OneDrive).
WINDOWS_FOLDERS = {
    "desktop": ("{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}", "Desktop"),
    "documents": ("{FDD39AD0-238F-46AF-ADB4-6C85480369C7}", "Documents"),
    "downloads": ("{374DE290-123F-4565-9164-39C4925E467B}", "Downloads"),
}
# The Spanish names in the settings (up to v0.6) are still valid.
_SPANISH_CODES = {
    "escritorio": "desktop",
    "documentos": "documents",
    "descargas": "downloads",
}

# These folders are never entered and these files never read.
FORBIDDEN_FOLDERS = {
    ".git",
    ".ssh",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "appdata",
}
FORBIDDEN_FILES = {".env", "id_rsa", "id_ed25519", "id_ecdsa"}
FORBIDDEN_EXTENSIONS = {".pem", ".key", ".pfx", ".p12", ".kdbx", ".env"}

# What it can read as text.
TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".log",
    ".ini",
    ".yaml",
    ".yml",
    ".xml",
    ".html",
    ".htm",
    ".css",
    ".js",
    ".ts",
    ".py",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".cs",
    ".sql",
    ".sh",
    ".bat",
    ".ps1",
    ".tex",
    ".srt",
    ".rtf",
}


# ---------------------------------------------------------------- allowed folders


def _known_folder(guid: str) -> Path | None:
    """The real path of a special folder (Windows' SHGetKnownFolderPath)."""
    try:
        guid_bytes = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(guid).bytes_le)
        path = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(
            guid_bytes, 0, None, ctypes.byref(path)
        ):
            return None
        result = Path(path.value)
        ctypes.windll.ole32.CoTaskMemFree(path)
        return result
    except (AttributeError, OSError, ValueError):  # not Windows
        return None


def windows_folder(code: str) -> Path:
    """The user's Desktop, Documents or Downloads folder ("desktop", "documents"...)."""
    guid, usual_name = WINDOWS_FOLDERS[code]
    return _known_folder(guid) or Path.home() / usual_name


def _allowed_folders() -> dict[str, Path]:
    """{"desktop": Path(...), ...} from files.folders in the settings. The key is
    the code of a special folder, or the name of a folder written by hand."""
    names = load_config().get("files", {}).get("folders") or []
    folders = {}
    for name in names:
        key = strip_accents(str(name).strip().lower())
        key = _SPANISH_CODES.get(key, key)
        if key in WINDOWS_FOLDERS:
            path = windows_folder(key)
        else:  # a path written by hand (in config.local.yaml)
            path = Path(os.path.expanduser(str(name)))
            key = path.name
        if path.is_dir():
            folders[key] = path.resolve()
    return folders


FOLDERS = _allowed_folders()


def _label(key: str, code: str | None = None) -> str:
    """The name shown for an allowed folder: "Escritorio" or "Desktop"."""
    if key not in WINDOWS_FOLDERS:
        return key
    text_key = f"files.folder_{key}"
    return TEXTS[code][text_key] if code else t(text_key)


def labels() -> dict[str, Path]:
    """The allowed folders with their name in the current language: {"Escritorio": Path}."""
    return {_label(key): path for key, path in FOLDERS.items()}


def _inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def allowed(path: Path) -> bool:
    """May Echo look at this path?"""
    path = path.resolve()  # resolves "..", folder shortcuts, etc.
    base = next((f for f in FOLDERS.values() if _inside(path, f)), None)
    if base is None:
        return False  # outside the allowed folders
    if _inside(path, ROOT.resolve()):
        return False  # Echo's folder: secrets and personal data
    # Only what's below the allowed folder is checked (otherwise an allowed
    # folder that lived inside "AppData" would be blocked).
    if any(part.lower() in FORBIDDEN_FOLDERS for part in path.relative_to(base).parts):
        return False
    name = path.name.lower()
    return not (
        name in FORBIDDEN_FILES
        or path.suffix.lower() in FORBIDDEN_EXTENSIONS
        or name.startswith(".env")
    )


def show(path: Path) -> str:
    """'Escritorio/apuntes/tema1.pdf' (without revealing C:/Users/...)."""
    path = path.resolve()
    for key, folder in FOLDERS.items():
        if _inside(path, folder):
            relative = path.relative_to(folder).as_posix()
            label = _label(key)
            return label if relative == "." else f"{label}/{relative}"
    return path.name


def walk(folder: Path, folders: bool = False, exclude: frozenset = frozenset()):
    """Every allowed file of a folder and its subfolders (or, with folders=True,
    the subfolders). Stops at MAX_FILES_CHECKED.
    exclude: names of folders (lowercase) that aren't even entered.
    """
    checked = 0
    for root, subfolders, names in os.walk(folder):
        # Remove from the list the folders not to visit (os.walk respects it).
        subfolders[:] = [
            s
            for s in subfolders
            if not s.startswith(".")
            and s.lower() not in exclude
            and allowed(Path(root) / s)
        ]
        for name in subfolders if folders else names:
            checked += 1
            if checked > MAX_FILES_CHECKED:
                return
            path = Path(root) / name
            if allowed(path):
                yield path


# Words that don't count when searching: "la factura de la luz" searches
# "factura" and "luz"; "the electricity bill" searches "electricity" and "bill".
STOP_WORDS = {
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "de",
    "del",
    "mi",
    "mis",
    "y",
    "en",
    "archivo",
    "fichero",
    "documento",
    "carpeta",
    "the",
    "a",
    "an",
    "of",
    "my",
    "and",
    "in",
    "file",
    "document",
    "folder",
}


def _words(text: str) -> str:
    """To compare names: without accents or case, and _ - . as spaces
    ("Ensayo_IA.txt" and "ensayo ia txt" become equal)."""
    return " ".join(re.split(r"[\s_\-.]+", strip_accents(text.lower()))).strip()


def _match(path: Path, wanted: str) -> int:
    """0 if it doesn't look alike; 2 if the name is exactly what's wanted; 1 if
    it has all its words ("factura de la luz" -> "factura luz.docx")."""
    name, only_name = _words(path.name), _words(path.stem)
    wanted = _words(wanted)
    if wanted in (name, only_name):
        return 2
    words = [w for w in wanted.split() if w not in STOP_WORDS]
    return 1 if words and all(w in name for w in words) else 0


def _find(wanted: str, folders: bool = False) -> list[Path]:
    """Files (or folders) that look like what's wanted, the exact ones first."""
    found = [
        (points, path)
        for folder in FOLDERS.values()
        for path in walk(folder, folders)
        if (points := _match(path, wanted))
    ]
    exact = [p for points, p in found if points == 2]
    return exact or [p for _, p in found]


# ---------------------------------------------------------------- finding a file


def _every_label() -> dict[str, Path]:
    """Every name of the allowed folders, in every language (without accents)."""
    every = {}
    for key, path in FOLDERS.items():
        for code in LANGUAGES:
            every[strip_accents(_label(key, code).lower())] = path
        every[strip_accents(key.lower())] = path
    return every


def resolve(text: str, folder: bool = False) -> Path | str:
    """From what the user or the model writes to an allowed path.

    Accepts "Escritorio/apuntes.txt" (or "Desktop/apuntes.txt"), "apuntes" or
    "los apuntes de física" (it searches for it) or a full path. Returns the
    path, or a text with the problem.
    """
    text = text.strip().strip('"').lstrip("@").replace("\\", "/").strip("/")
    if not text:
        return t("files.missing")

    first, _, rest = text.partition("/")
    every = _every_label()
    what = t("files.a_folder" if folder else "files.a_file")
    folders_text = ", ".join(labels())
    if strip_accents(first.lower()) in every:
        path = every[strip_accents(first.lower())] / rest
    elif Path(text).is_absolute():
        path = Path(text)
    else:
        # Only a name or some words: searched in the allowed folders.
        found = _find(text, folders=folder)
        if not found:
            return t("files.not_found", what=what, text=text, folders=folders_text)
        if len(found) > 1:
            listed = "; ".join(show(p) for p in found[:5])
            return t("files.several", list=listed)
        path = found[0]

    if not allowed(path):
        return t("files.not_allowed", text=text, folders=folders_text)
    if not path.exists():
        return t("files.does_not_exist", file=show(path))
    if folder != path.is_dir():
        is_what = t("files.is_folder" if path.is_dir() else "files.is_file")
        return f"'{show(path)}' {is_what}."
    return path


# ---------------------------------------------------------------- reading


def read_text(path: Path) -> str:
    """All the text of a file (text, PDF or Word). ValueError if it can't read it."""
    extension = path.suffix.lower()
    if extension == ".pdf":
        from pypdf import PdfReader  # imported here: only needed with PDFs

        pages = PdfReader(path).pages
        page = t("files.page")
        return "\n\n".join(
            f"[{page} {i}]\n{p.extract_text() or ''}" for i, p in enumerate(pages, 1)
        )
    if extension == ".docx":
        from docx import Document

        document = Document(path)
        lines = [p.text for p in document.paragraphs]
        for table in document.tables:
            lines += [" | ".join(c.text for c in row.cells) for row in table.rows]
        return "\n".join(lines)
    if extension in TEXT_EXTENSIONS or not extension:
        data = path.read_bytes()
        for encoding in ("utf-8-sig", "cp1252"):  # cp1252: old Windows texts
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        return data.decode("utf-8", errors="replace")
    raise ValueError(t("files.unknown_type", extension=extension))


def size_text(size: int) -> str:
    """1234567 -> '1,2 MB' ('1.2 MB' in English)."""
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            if unit == "B":
                return f"{size:.0f} {unit}"
            text = f"{size:.1f} {unit}"
            return text if t("files.decimal_point") == "." else text.replace(".", ",")
        size /= 1024
    return ""


def _describe(path: Path, only_name: bool = False) -> str:
    """'Escritorio/apuntes.pdf (1,2 MB, cambiado el 03/10/2026)'."""
    data = path.stat()
    changed = datetime.fromtimestamp(data.st_mtime).astimezone()  # local time
    name = path.name if only_name else show(path)
    return t(
        "files.description",
        name=name,
        size=size_text(data.st_size),
        date=f"{changed:%d/%m/%Y}",
    )


# ---------------------------------------------------------------- tools


@tool
def find_files(text: str) -> str:
    """Finds the user's files by their name (in Documents, Desktop and Downloads). Use it for "where are my physics notes?", "find my PDFs about...".

    Args:
        text: Part of the file's name, e.g. "physics", "invoice" or ".pdf".
    """
    if not (text or "").strip():
        return t("files.missing_search")
    found = _find(text)
    if not found:
        return t("files.no_file_with", text=text, folders=", ".join(labels()))
    # the most recent first
    found.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    lines = [_describe(p) for p in found[:MAX_RESULTS]]
    if len(found) > MAX_RESULTS:
        lines.append(t("files.more", count=len(found) - MAX_RESULTS))
    return "\n".join(lines)


@tool
def read_file(path: str, part: int = 1) -> str:
    """Reads a file of the user (text, code, PDF or Word) to summarise it or answer about it. Read only. Long ones come in parts.

    Args:
        path: The path find_files gives ("Desktop/notes.txt") or, if you don't know it, a word of its name ("invoice"): the tool searches for it.
        part: Which part to read (1 the first). Ask for the next one only if needed.
    """
    file = resolve(path)
    if isinstance(file, str):
        return file
    try:
        text = read_text(file)
    except ValueError as error:
        return t("files.cannot_read", file=show(file), error=error)
    except Exception as error:  # noqa: BLE001 (broken PDF, damaged Word...: reported)
        return t("files.damaged", file=show(file), error=error)
    if not text.strip():
        return t("files.no_text", file=show(file))

    total = max(1, math.ceil(len(text) / PART_CHARACTERS))
    try:
        part = min(max(1, int(part)), total)
    except (TypeError, ValueError):
        part = 1
    piece = text[(part - 1) * PART_CHARACTERS : part * PART_CHARACTERS]
    header = t("files.part_header", file=show(file), part=part, total=total) + "\n"
    if part < total:
        # Not every part fits at once in the model's memory: it must say so
        # instead of summarising half a file as if it were whole.
        footer = "\n" + t("files.part_footer", part=part, total=total, next=part + 1)
    else:
        footer = "\n" + t("files.end")
    return header + piece + footer


@tool
def list_folder(folder: str = "") -> str:
    """Lists what's in a folder of the user. Without a folder, says which folders Echo can look at.

    Args:
        folder: E.g. "Downloads" or "Documents/class". Empty ("") to see the available ones.
    """
    if not (folder or "").strip():
        return t("files.can_look", folders=", ".join(labels()))
    path = resolve(folder, folder=True)
    if isinstance(path, str):
        return path

    entries = [e for e in path.iterdir() if not e.name.startswith(".") and allowed(e)]
    subfolders = sorted(
        (e for e in entries if e.is_dir()), key=lambda e: e.name.lower()
    )
    names = sorted((e for e in entries if e.is_file()), key=lambda e: e.name.lower())
    lines = [f"[{t('files.folder')}] {f.name}" for f in subfolders] + [
        _describe(f, only_name=True) for f in names
    ]
    if not lines:
        return t("files.empty", folder=show(path))
    if len(lines) > 50:
        lines = [*lines[:50], t("files.more", count=len(lines) - 50)]
    return f"{show(path)}:\n" + "\n".join(lines)
