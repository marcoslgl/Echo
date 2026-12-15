"""Long-term memory: what the user asks Echo to remember ("recuerda que...",
"remember that...").

- Each memory is a sentence with its embedding (the same model as the RAG),
  stored in data/memory.sqlite (not tracked).
- Before every message, the brain asks note() for a note for the model with
  the relevant memories. The code does it: it doesn't depend on the model
  remembering to search.
- If the message starts with "recuerda que..." / "remember that...", note()
  saves it itself, with the user's words: the model sometimes said "I'll
  remember" without saving anything, or embellished the fact. The remember
  tool is there for other ways of asking.
- If the new fact looks like one it already remembered, it asks the user
  whether to replace it: similarity alone isn't enough ("mi hermana se llama
  Ana" and "mi madre se llama Ana" are closer than a real correction).
"""

import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from echo import documents
from echo.config import DATA
from echo.dates import now, strip_accents
from echo.language import t

DATABASE = DATA / "memory.sqlite"
# Up to this many memories, the model gets all of them (about 400 tokens).
ALL_UP_TO = 12
# With more, only the ones closest to the user's message, and at most these.
MAX_RELEVANT = 6
THRESHOLD = 0.40
# From here on, the new fact may correct a memory: the user is asked.
SIMILAR = 0.75
# From here on, it's the same fact in other words: it isn't duplicated.
SAME = 0.97

# "Recuerda que...", "acuérdate de que...", "que no se te olvide que...",
# "remember that...", "don't forget that..." (without accents: the text is
# compared without them). "Recuérdame" / "remind me" don't count: those are
# reminders.
ASKS_TO_REMEMBER = re.compile(
    r"^\s*(?:oye,?\s+|hey,?\s+|echo,?\s+)?"
    r"(?:recuerda|acuerdate(?: de)?|que no se te olvide|no (?:te )?olvides(?: de)?"
    r"|remember|don'?t forget|do not forget)"
    r",?\s+(?:que|that)\s+(.+)$",
    re.IGNORECASE | re.DOTALL,
)
# With a when ("mañana", "el lunes", "el 16", "16/10", "a las 10", "tomorrow",
# "at 10"), it's a reminder or an event, not a fact about the user: the model
# decides. A loose number doesn't count ("recuerda que tengo 2 hermanos" is a fact).
WHEN = re.compile(
    r"\b(hoy|mañana|lunes|martes|miercoles|jueves|viernes|sabado|domingo"
    r"|(el|dia) \d{1,2}|\d{1,2}/\d{1,2}|a las? \d{1,2}"
    r"|today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    r"|on the \d{1,2}|at \d{1,2})\b"
)


@dataclass
class Memory:
    id: int
    text: str
    date: datetime


def _connect() -> sqlite3.Connection:
    DATABASE.parent.mkdir(exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master")}
    if "recuerdos" in tables and "memories" not in tables:
        # The Spanish table of versions up to 0.7: renamed, nothing is lost.
        connection.executescript(
            "ALTER TABLE recuerdos RENAME TO memories;"
            "ALTER TABLE memories RENAME COLUMN texto TO text;"
            "ALTER TABLE memories RENAME COLUMN fecha TO date;"
        )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS memories ("
        "id INTEGER PRIMARY KEY, text TEXT, date TEXT, vector BLOB)"
    )
    return connection


def every_memory() -> list[Memory]:
    """Every memory, from oldest to newest."""
    with _connect() as connection:
        rows = connection.execute("SELECT id, text, date FROM memories ORDER BY id")
        return [Memory(i, text, datetime.fromisoformat(d)) for i, text, d in rows]


def _compare(vector: list[float]) -> list[tuple[float, Memory]]:
    """[(similarity, memory)] from most to least similar to a vector."""
    with _connect() as connection:
        rows = connection.execute("SELECT id, text, date, vector FROM memories")
        result = [
            (
                documents.similarity(vector, blob),
                Memory(i, text, datetime.fromisoformat(d)),
            )
            for i, text, d, blob in rows
        ]
    return sorted(result, key=lambda pair: pair[0], reverse=True)


def _similar(question: str) -> list[tuple[float, Memory]]:
    """The memories from most to least similar to a question of the user's. The
    question carries the instruction that helps Qwen3-Embedding search."""
    return _compare(documents.embed([documents.QUERY_INSTRUCTION + question])[0])


def save(text: str, confirm: Callable[[str], bool] | None = None) -> str:
    """Saves a memory and returns what happened, in a sentence for the model.

    If there was an almost identical one, it isn't duplicated. If there was a
    similar one (maybe the user is correcting it), the user is asked whether to
    replace it; without a way to ask, both are kept.
    """
    text = " ".join(text.split()).strip(" .")
    vector = documents.embed([text])[0]
    similar = _compare(vector)
    score, previous = similar[0] if similar else (0.0, None)
    date = now().isoformat(timespec="seconds")
    with _connect() as connection:
        if previous and score >= SAME:
            return t("memory.already_known", old=previous.text)
        if (
            previous
            and score >= SIMILAR
            and confirm
            and confirm(t("memory.replace_question", old=previous.text, new=text))
        ):
            connection.execute(
                "UPDATE memories SET text = ?, date = ?, vector = ? WHERE id = ?",
                (text, date, documents.to_bytes(vector), previous.id),
            )
            return t("memory.replaced", old=previous.text, new=text)
        connection.execute(
            "INSERT INTO memories (text, date, vector) VALUES (?, ?, ?)",
            (text, date, documents.to_bytes(vector)),
        )
        return t("memory.saved", new=text)


def search(text: str, count: int = 3) -> list[tuple[float, Memory]]:
    """The memories closest to a text ("lo del pádel"), to forget them."""
    return _similar(text)[:count]


def delete(ids: list[int]) -> None:
    with _connect() as connection:
        connection.executemany("DELETE FROM memories WHERE id = ?", [(i,) for i in ids])


def relevant(message: str) -> list[str]:
    """The memories that may matter for this message of the user's."""
    memories = every_memory()
    if len(memories) <= ALL_UP_TO:
        return [m.text for m in memories]
    return [
        m.text for score, m in _similar(message)[:MAX_RELEVANT] if score >= THRESHOLD
    ]


def asks_to_remember(message: str) -> str | None:
    """'Recuerda que X' -> 'X'. None if it doesn't ask, or if it has a date or
    time ("recuerda que mañana a las 10...": that's a reminder)."""
    found = ASKS_TO_REMEMBER.match(strip_accents(message.lower()))
    if not found:
        return None
    # The fact with the user's capitals and accents: the same piece of the original.
    fact = message[found.start(1) :].strip()
    if WHEN.search(strip_accents(fact.lower())):
        return None
    return fact


def note(
    message: str, name: str, confirm: Callable[[str], bool] | None = None
) -> tuple[str, tuple[str, dict, str] | None]:
    """For the brain, before the user's message: (note for the model, what was done).

    - The note: what Echo remembers about the user that is relevant.
    - What was done: if the user said "recuerda que...", it's saved right here
      and returned as the tool the model would have used ("remember",
      {"fact": ...}, result), so the brain writes it into the history that way.
      Otherwise None.
    """
    done = None
    fact = asks_to_remember(message)
    if fact:
        done = ("remember", {"fact": fact}, save(fact, confirm))

    # It only talks about facts about the user: with "answer with this without
    # searching" or "it's the ONLY thing you know", the model stopped using
    # tools for everything (it answered the weather from memory).
    memories = relevant(message)
    if memories:
        listed = "\n".join(f"- {m}" for m in memories)
        return t("memory.note", name=name, memories=listed), done
    return t("memory.note_empty", name=name), done
