"""Quick notes: writing things down, lists (like the shopping list) and checking them.

- Each note has a title and some lines: so "add cheese to the shopping list"
  only adds a line to the note "Shopping list".
- Stored in data/notes.json (never committed). Careful: in plain text, not
  encrypted; better not to write down important passwords.
- Deleting a note or removing something from a list asks for confirmation.
"""

import json
from datetime import date

from echo.config import DATA
from echo.dates import day_name, strip_accents, today
from echo.language import t
from echo.tools import needs_confirmation, tool

FILE = DATA / "notes.json"

# Each note: {"id": 1, "title": "Shopping list", "lines": ["milk", "bread"],
#             "created": "2026-10-02", "modified": "2026-10-02"}

# The Spanish keys used up to v0.6: they're renamed when the file is read.
_OLD_KEYS = {
    "titulo": "title",
    "lineas": "lines",
    "creada": "created",
    "modificada": "modified",
}


# ---------------------------------------------------------------- saving and loading


def _load() -> list[dict]:
    if not FILE.exists():
        return []
    notes = json.loads(FILE.read_text(encoding="utf-8"))
    return [{_OLD_KEYS.get(k, k): v for k, v in note.items()} for note in notes]


def _save(notes: list[dict]) -> None:
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")


def _normalize(text: str) -> str:
    """To compare regardless of case and accents."""
    return strip_accents((text or "").strip().lower())


def _find_by_title(notes: list[dict], title: str) -> list[dict]:
    """Notes whose title matches. If there's an exact one, only that one; if
    not, those that contain what's wanted ("compra" finds "Lista de la compra")."""
    wanted = _normalize(title)
    if not wanted:
        return []
    exact = [n for n in notes if _normalize(n["title"]) == wanted]
    return exact or [n for n in notes if wanted in _normalize(n["title"])]


def _describe(note: dict) -> str:
    """A note with its content, as text."""
    content = "; ".join(note["lines"]) or t("notes_tool.empty_note")
    return t("notes_tool.description", title=note["title"], content=content)


def all_notes() -> list[dict]:
    """Every note, the last modified first. The /notes command uses it."""
    return sorted(_load(), key=lambda n: n["modified"], reverse=True)


def notes_titled(title: str) -> list[dict]:
    """Notes whose title matches (a part is enough). The /notes command uses it."""
    return _find_by_title(_load(), title)


def _pick_one(found: list[dict], title: str) -> dict | str:
    """The note if there's exactly one; if not, a text explaining the problem."""
    if not found:
        return t("notes_tool.not_found", title=title)
    if len(found) > 1:
        options = ", ".join(f"'{n['title']}'" for n in found)
        return t("notes_tool.several", title=title, options=options)
    return found[0]


# ---------------------------------------------------------------- tools


@tool
def create_note(title: str, content: str = "") -> str:
    """Writes down a new note. Use it for "write down that...", "note...", "make a list of...". To add to a note that already exists use add_to_note.

    Args:
        title: A short title, for example "Grandparents' wifi" or "Shopping list".
        content: What to write down. If it's a list, separate the items with commas: "milk, bread, eggs".
    """
    title = (title or "").strip()
    if not title:
        return t("notes_tool.missing_title")
    notes = _load()
    if any(_normalize(n["title"]) == _normalize(title) for n in notes):
        return t("notes_tool.exists", title=title)

    lines = [part.strip() for part in (content or "").split(",") if part.strip()]
    note = {
        "id": max((n["id"] for n in notes), default=0) + 1,
        "title": title,
        "lines": lines,
        "created": today().isoformat(),
        "modified": today().isoformat(),
    }
    notes.append(note)
    _save(notes)
    return t("notes_tool.saved", note=_describe(note))


@tool
def add_to_note(title: str, text: str) -> str:
    """Adds one or several things to a note that already exists, for example "add cheese to the shopping list". If the note doesn't exist, it creates it.

    Args:
        title: The note's title (a part is enough: "shopping" for "Shopping list").
        text: What to add. Several things separated by commas: "cheese, tomatoes".
    """
    new = [part.strip() for part in (text or "").split(",") if part.strip()]
    if not new:
        return t("notes_tool.missing_text")

    notes = _load()
    found = _find_by_title(notes, title)
    if not found:
        return f"{create_note(title, text)} {t('notes_tool.created_instead')}"
    note = _pick_one(found, title)
    if isinstance(note, str):
        return note

    note["lines"].extend(new)
    note["modified"] = today().isoformat()
    _save(notes)
    return t("notes_tool.added", note=_describe(note))


@tool
def list_notes() -> str:
    """Lists every saved note with its content. Use it for "what notes do I have?"."""
    notes = _load()
    if not notes:
        return t("notes_tool.none")
    return "\n".join(_describe(n) for n in notes)


@tool
def search_notes(text: str) -> str:
    """Searches notes by words (in the title or the content) and says what they say. Use it for "what's on the shopping list?", "what did I write about the wifi?"...

    Args:
        text: The word or words to search for, for example "shopping" or "wifi".
    """
    wanted = _normalize(text)
    if not wanted:
        return t("notes_tool.missing_search")
    found = [
        n
        for n in _load()
        if wanted in _normalize(n["title"])
        or any(wanted in _normalize(line) for line in n["lines"])
    ]
    if not found:
        return t("notes_tool.nothing", text=text)
    return "\n".join(
        t(
            "notes_tool.written",
            note=_describe(n),
            day=day_name(date.fromisoformat(n["created"])),
        )
        for n in found
    )


def _remove_question(title: str, text: str) -> str:
    return t("notes_tool.remove_question", text=text, title=title)


@tool
@needs_confirmation(_remove_question)
def remove_from_note(title: str, text: str) -> str:
    """Removes something from a note, for example "take the milk off the shopping list". Call it directly, without asking first: the tool itself asks the user for confirmation.

    Args:
        title: The note's title (a part is enough: "shopping").
        text: What to remove, for example "milk".
    """
    notes = _load()
    note = _pick_one(_find_by_title(notes, title), title)
    if isinstance(note, str):
        return note

    wanted = _normalize(text)
    remaining = [line for line in note["lines"] if wanted not in _normalize(line)]
    if len(remaining) == len(note["lines"]):
        return t("notes_tool.not_in_note", text=text, title=note["title"])
    note["lines"] = remaining
    note["modified"] = today().isoformat()
    _save(notes)
    return t("notes_tool.removed", note=_describe(note))


def _delete_question(title: str) -> str:
    note = _pick_one(_find_by_title(_load(), title), title)
    if isinstance(note, str):
        return t("notes_tool.delete_question", title=title)
    return t("notes_tool.delete_whole_question", title=note["title"])


@tool
@needs_confirmation(_delete_question)
def delete_note(title: str) -> str:
    """Deletes a whole note. Call it directly, without asking first: the tool itself asks the user for confirmation.

    Args:
        title: The note's title (a part is enough: "wifi" for "Grandparents' wifi").
    """
    notes = _load()
    note = _pick_one(_find_by_title(notes, title), title)
    if isinstance(note, str):
        return note
    notes.remove(note)
    _save(notes)
    return t("notes_tool.deleted", title=note["title"])
