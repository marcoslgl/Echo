"""RAG: searching inside the user's documents (notes, PDFs, Word...).

How it works:
1. Index: every document in the allowed folders (the same ones Echo can read)
   is split into chunks of about 1000 characters, and for each chunk its
   "embedding" is calculated: a list of 1024 numbers that sums up what it's
   about. Everything is stored in data/documents.sqlite.
2. Search: the question's embedding is calculated and the numbers compared.
   Chunks about the same thing have similar numbers even without the same
   words ("entropía" finds "desorden").
3. Up to date: each file's modification date and size are stored. Before
   searching they are compared, and only what's new or changed is indexed
   again; what was deleted is removed.

The embeddings are calculated by Ollama with qwen3-embedding:0.6b (local and free).
"""

import re
import sqlite3
import threading
from array import array
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from ollama import Client

from echo.config import DATA, load_config
from echo.tools import files

DATABASE = DATA / "documents.sqlite"
MODEL = "qwen3-embedding:0.6b"
EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_SIZE = 30 * 1024 * 1024  # 30 MB: anything bigger is unlikely to be notes
CHUNK = 1000  # characters per chunk
OVERLAP = 150  # characters repeated between chunks, so ideas aren't cut
PER_BATCH = 16  # chunks sent to Ollama together
# Below this similarity, the chunk has nothing to do with the question
# (tested: "receta de tortilla" gave 0.25 with the notes; "mi horario", 0.42).
THRESHOLD = 0.35
# If the way documents are split changes, raise this and everything is indexed again.
VERSION = 3
# Why a document has no chunks (in /docs they are summed up, not listed).
NO_TEXT = "no_text"  # if it's a PDF, it may be scanned
TOO_SHORT = "too_short"
UNREADABLE = "unreadable: "  # followed by the error
# Always the same num_ctx: if it changes, Ollama loads the model again.
OPTIONS = {"num_ctx": 2048}
# Qwen3-Embedding searches better if the question (not the documents) has this.
QUERY_INSTRUCTION = (
    "Instruct: Given a question, retrieve passages from the user's documents "
    "that answer it\nQuery: "
)

# Only one thread indexing at a time (when Echo opens and before searching).
_lock = threading.Lock()


@dataclass
class Fragment:
    path: str  # as the user sees it: "Escritorio/ModelosIA/tema2.pdf"
    text: str
    score: float  # from -1 to 1: the higher, the more it's about the same thing


@cache
def _client() -> Client:
    """Always the same client: opening a new connection to "localhost" on
    Windows takes ~2 s (it tries IPv6 first, where Ollama doesn't listen)."""
    return Client(host=load_config()["brain"]["host"])


def _migrate_spanish_tables(connection: sqlite3.Connection) -> None:
    """Up to v0.7 the tables and errors were in Spanish: renamed in place, so
    the index doesn't have to be rebuilt."""
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master")}
    if "archivos" not in tables or "files" in tables:
        return
    connection.executescript(
        """
        DROP INDEX IF EXISTS trozos_ruta;
        ALTER TABLE archivos RENAME TO files;
        ALTER TABLE files RENAME COLUMN ruta TO path;
        ALTER TABLE files RENAME COLUMN tamano TO size;
        ALTER TABLE files RENAME COLUMN trozos TO chunks;
        ALTER TABLE trozos RENAME TO chunks;
        ALTER TABLE chunks RENAME COLUMN ruta TO path;
        ALTER TABLE chunks RENAME COLUMN numero TO number;
        ALTER TABLE chunks RENAME COLUMN texto TO text;
        UPDATE files SET error = 'no_text' WHERE error LIKE 'sin texto%';
        UPDATE files SET error = 'too_short' WHERE error = 'demasiado corto';
        UPDATE files SET error = 'unreadable: ' || substr(error, 19)
            WHERE error LIKE 'no se puede leer: %';
        """
    )


def _connect() -> sqlite3.Connection:
    DATABASE.parent.mkdir(exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    _migrate_spanish_tables(connection)
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS files (
            path TEXT PRIMARY KEY,   -- full path on disk
            mtime REAL,              -- modification date
            size INTEGER,
            chunks INTEGER,
            error TEXT               -- why it couldn't be read (or NULL)
        );
        CREATE TABLE IF NOT EXISTS chunks (
            path TEXT,
            number INTEGER,
            text TEXT,
            vector BLOB              -- the 1024 numbers, in binary
        );
        CREATE INDEX IF NOT EXISTS chunks_path ON chunks(path);
        """
    )
    # An index from an older version (split differently): emptied, and the
    # next sync builds it again from scratch.
    if connection.execute("PRAGMA user_version").fetchone()[0] != VERSION:
        connection.execute("DELETE FROM files")
        connection.execute("DELETE FROM chunks")
        connection.execute(f"PRAGMA user_version = {VERSION}")
        connection.commit()
    return connection


def split_into_chunks(text: str) -> list[str]:
    """Splits a text into chunks of ~CHUNK characters that overlap a little,
    cutting at a space so words aren't broken."""
    text = re.sub(r"[ \t]+", " ", text)
    # Some PDFs come out with one word per line ("Escribirlas\n \na\n \nmano"):
    # if almost every line has a single word, it's all joined.
    lines = [line for line in text.split("\n") if line.strip()]
    if lines and sum(len(line.split()) == 1 for line in lines) > 0.6 * len(lines):
        text = " ".join(text.split())
    text = re.sub(r"\n\s*\n\s*", "\n\n", text).strip()
    chunks, start = [], 0
    while start < len(text):
        end = min(start + CHUNK, len(text))
        if end < len(text):
            space = text.rfind(" ", start + CHUNK // 2, end)
            end = space if space > 0 else end
        chunk = text[start:end].strip()
        if len(chunk) > 40:  # a 3-word chunk says nothing
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - OVERLAP, start + 1)
    return chunks


def embed(texts: list[str]) -> list[list[float]]:
    """The embeddings of some texts. The memory uses them too (memory.py)."""
    response = _client().embed(
        model=MODEL, input=texts, options=OPTIONS, keep_alive="5m"
    )
    return response.embeddings


def to_bytes(vector: list[float]) -> bytes:
    """A vector in binary, to store it in SQLite (4 bytes per number)."""
    return array("f", vector).tobytes()


def similarity(query: list[float], stored: bytes) -> float:
    """From -1 to 1: how similar two vectors are (one already in binary).

    Ollama's vectors come normalized (length 1): the dot product is the
    similarity (cosine) directly.
    """
    vector = array("f")
    vector.frombytes(stored)
    return sum(a * b for a, b in zip(query, vector, strict=True))


def documents_on_disk() -> dict[Path, tuple[float, int]]:
    """{path: (modification date, size)} of the allowed documents, without
    those inside a folder of documents.exclude."""
    # Excluded folders aren't even entered: walking the ~1000 files of some
    # practice data took 0.7 s on every search.
    exclude = frozenset(
        str(name).strip().lower()
        for name in load_config().get("documents", {}).get("exclude") or []
    )
    found = {}
    for folder in files.PERMITIDAS.values():
        for path in files.recorrer(folder, excluir=exclude):
            if path.suffix.lower() not in EXTENSIONS:
                continue
            try:
                info = path.stat()
            except OSError:
                continue
            if 0 < info.st_size <= MAX_SIZE:
                found[path] = (info.st_mtime, info.st_size)
    return found


def sync(report=None) -> dict[str, int]:
    """Updates the index: indexes what's new and changed, removes what's gone.

    'report' (optional) receives the path of every file being indexed, to show
    the progress. Returns how many of each: {"new", "changed", "deleted",
    "errors"}.
    """
    with _lock, _connect() as connection:
        on_disk = documents_on_disk()
        stored = {
            Path(path): (mtime, size)
            for path, mtime, size in connection.execute(
                "SELECT path, mtime, size FROM files"
            )
        }
        summary = {"new": 0, "changed": 0, "deleted": 0, "errors": 0}

        for path in stored.keys() - on_disk.keys():
            connection.execute("DELETE FROM files WHERE path = ?", (str(path),))
            connection.execute("DELETE FROM chunks WHERE path = ?", (str(path),))
            summary["deleted"] += 1

        for path, (mtime, size) in on_disk.items():
            if stored.get(path) == (mtime, size):
                continue  # the same as last time: nothing to do
            summary["changed" if path in stored else "new"] += 1
            if report:
                report(files.mostrar(path))
            error = _index(connection, path)
            if error:
                summary["errors"] += 1
            connection.execute(
                "INSERT OR REPLACE INTO files VALUES (?, ?, ?, "
                "(SELECT COUNT(*) FROM chunks WHERE path = ?), ?)",
                (str(path), mtime, size, str(path), error),
            )
            connection.commit()  # file by file: if it's interrupted, what's done stays
        return summary


def _index(connection: sqlite3.Connection, path: Path) -> str | None:
    """Splits a file and stores its vectors. Returns the error, if any."""
    connection.execute("DELETE FROM chunks WHERE path = ?", (str(path),))
    try:
        text = files.leer_texto(path)
    except Exception as error:  # noqa: BLE001 (broken PDF, protected...: noted, and on we go)
        return f"{UNREADABLE}{error}"
    chunks = split_into_chunks(text)
    if not chunks:
        if not text.replace("[Página", "").strip(" \n0123456789]"):
            # Typical of a scanned PDF: they're pictures of pages, without text.
            return NO_TEXT
        return TOO_SHORT  # a few words: nothing to search
    for start in range(0, len(chunks), PER_BATCH):
        batch = chunks[start : start + PER_BATCH]
        for number, (chunk, vector) in enumerate(
            zip(batch, embed(batch), strict=True), start=start
        ):
            connection.execute(
                "INSERT INTO chunks VALUES (?, ?, ?, ?)",
                (str(path), number, chunk, to_bytes(vector)),
            )
    return None


def search(question: str, count: int = 3) -> list[Fragment]:
    """The chunks of the user's documents most related to the question.

    3 and no more: with 38 tools and the memory, 4 chunks left the prompt at
    ~7700 of 8192 tokens, with no room for long answers.
    """
    sync()  # in case something was added or changed since last time
    query = embed([QUERY_INSTRUCTION + question])[0]
    with _connect() as connection:
        results = [
            (similarity(query, blob), path, text)
            for path, text, blob in connection.execute(
                "SELECT path, text, vector FROM chunks"
            )
        ]
    results.sort(reverse=True)
    chosen, seen = [], set()
    for score, path, text in results:
        if score < THRESHOLD or len(chosen) == count:
            break
        if text in seen:
            continue  # the same file copied in two folders: once is enough
        seen.add(text)
        chosen.append(Fragment(files.mostrar(Path(path)), text, score))
    return chosen


def indexed() -> list[tuple[str, int, str | None]]:
    """[(path to show, number of chunks, error)] of what's in the index."""
    with _connect() as connection:
        rows = connection.execute(
            "SELECT path, chunks, error FROM files ORDER BY path"
        ).fetchall()
    return [(files.mostrar(Path(p)), c, e) for p, c, e in rows]
