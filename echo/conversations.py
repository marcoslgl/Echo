"""Saving, continuing and exporting conversations (/save, /load, /export).

- They are stored in data/conversations/, one .json file each (not tracked).
- The file has the whole history, tool results included: when it's
  continued, Echo knows what it knew.
- Exporting writes a readable .md in Documents/Echo/, with only what was
  written in the chat (no tool results and no attached files' text).
"""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from echo.config import DATA
from echo.dates import now, strip_accents
from echo.language import t
from echo.tools.files import CARPETAS_DE_WINDOWS, _carpeta_de_windows

FOLDER = DATA / "conversations"

# What attachments.py pastes into the message for every @file, in either
# language (a conversation may have been saved in the other one).
ATTACHMENT = re.compile(
    r"\n*--- (?:Archivo adjunto|Attached file): (.+?) ---\n.*?\n--- (?:Fin de|End of) \1 ---",
    re.DOTALL,
)


@dataclass
class Saved:
    """A saved conversation, without loading its messages."""

    name: str  # the file's, without .json: "fotosintesis"
    title: str  # as the user wrote it: "Fotosíntesis"
    saved: datetime
    messages: int


def file_name(title: str) -> str:
    """'¿Qué es la fotosíntesis?' -> 'que-es-la-fotosintesis'."""
    clean = strip_accents(title.lower()).replace("ñ", "n")
    return re.sub(r"[^a-z0-9]+", "-", clean).strip("-")[:60] or "conversation"


def automatic_title(history: list) -> str:
    """The start of the user's first message (without attachments): 'resume el tema 3 de…'."""
    first = next((m["content"] for m in history if m["role"] == "user"), "")
    words = ATTACHMENT.sub("", first).split()
    title = " ".join(words[:7])
    if not title:
        return t("conversation.default_title")
    return title + ("…" if len(words) > 7 else "")


def _to_dict(message) -> dict:
    """A history message as a plain dictionary (to save it as JSON).

    The model's are Message objects from the ollama library; the user's and
    the tools' are already dictionaries.
    """
    if hasattr(message, "model_dump"):
        return message.model_dump(exclude_none=True)
    return dict(message)


def _path(name: str) -> Path:
    return FOLDER / f"{name}.json"


def exists(name: str) -> bool:
    return _path(name).exists()


def save(name: str, title: str, history: list) -> None:
    """Saves (or overwrites) the conversation."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    data = {
        "title": title,
        "saved": now().isoformat(timespec="seconds"),
        "messages": [_to_dict(m) for m in history],
    }
    # First to a temporary file, then renamed: if something fails halfway, the
    # previous version is still intact.
    temporary = _path(name).with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    temporary.replace(_path(name))


def _read(path: Path) -> tuple[str, str, list[dict]]:
    """(title, saved date, messages) of a file. Files saved up to v0.7 have
    Spanish keys (titulo, guardada, mensajes): they are read too."""
    data = json.loads(path.read_text("utf-8"))
    return (
        data.get("title", data.get("titulo", path.stem)),
        data.get("saved", data.get("guardada")),
        data.get("messages", data.get("mensajes", [])),
    )


def load(name: str) -> tuple[str, list[dict]]:
    """(title, messages) of a saved conversation."""
    title, _saved, messages = _read(_path(name))
    return title, messages


def list_saved() -> list[Saved]:
    """The saved conversations, from the newest to the oldest."""
    found = []
    for file in FOLDER.glob("*.json"):
        try:
            title, saved, messages = _read(file)
            found.append(
                Saved(
                    name=file.stem,
                    title=title,
                    saved=datetime.fromisoformat(saved),
                    messages=sum(
                        m.get("role") in ("user", "assistant")
                        and bool(m.get("content"))
                        for m in messages
                    ),
                )
            )
        except (OSError, ValueError, TypeError):
            continue  # a broken file doesn't stop the others from showing
    return sorted(found, key=lambda s: s.saved, reverse=True)


def names() -> list[str]:
    """To autocomplete /load and /export with Tab."""
    return [s.name for s in list_saved()]


def find(text: str) -> str | None:
    """The saved name that matches what the user typed (or None).

    The exact name, the title or the start of either one works.
    """
    wanted = file_name(text)
    saved = list_saved()
    for s in saved:
        if wanted in (s.name, file_name(s.title)):
            return s.name
    similar = [s.name for s in saved if s.name.startswith(wanted)]
    return similar[0] if len(similar) == 1 else None


def turns(history: list) -> list[tuple[str, str]]:
    """[(role, text)] with only what shows in the chat: the user's messages and
    Echo's answers with text. Attachments become '📎 name'."""
    result = []
    for m in history:
        text = (m["content"] or "").strip()
        if m["role"] == "user":
            text = ATTACHMENT.sub(lambda a: f"\n📎 {a.group(1)}", text).strip()
        if m["role"] in ("user", "assistant") and text:
            result.append((m["role"], text))
    return result


def export_folder() -> Path:
    """Documents/Echo (the real Documents folder, even inside OneDrive)."""
    _label, guid, in_english = CARPETAS_DE_WINDOWS["documents"]
    documents = _carpeta_de_windows(guid) or Path.home() / in_english
    return documents / "Echo"


def export(title: str, history: list, user: str = "") -> Path:
    """Writes the conversation as Markdown and returns where it left it."""
    me = user or t("conversation.you")
    header = f"# {title}\n\n_{t('conversation.exported', day=f'{now():%d/%m/%Y}', hour=f'{now():%H:%M}')}_"
    blocks = [
        f"**{me if role == 'user' else 'Echo'}:**\n\n{text}"
        for role, text in turns(history)
    ]
    content = header + "\n\n" + "\n\n---\n\n".join(blocks) + "\n"

    folder = export_folder()
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"{now():%Y-%m-%d} {file_name(title)}.md"
    file.write_text(content, "utf-8")
    return file
