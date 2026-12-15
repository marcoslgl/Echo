"""Commands for the user's documents (RAG).

/docs          which documents Echo has indexed
/docs reindex  update the index now (only what's new, changed or deleted)

/docs reindex is rarely needed: Echo updates itself when it opens and before
every search.
"""

from collections import Counter
from pathlib import PurePosixPath

from echo import documents
from echo.commands import Context, command, table
from echo.language import t

# Up to how many documents without text are listed one by one in /docs.
MAX_LISTED = 5

# Why a document has no fragments, as stored in the index -> its text key.
_ERRORS = {documents.SIN_TEXTO: "docs.no_text", documents.MUY_CORTO: "docs.too_short"}


def _reindex(ctx: Context) -> None:
    with ctx.console.thinking(t("docs.checking")):
        try:
            summary = documents.sincronizar(avisar=ctx.console.progress)
        except Exception as error:  # noqa: BLE001 (Ollama closed...: say so and carry on)
            ctx.console.error(t("docs.failed", error=error))
            return
    changes = [
        t(f"docs.{what}", count=n)
        for what, n in summary.items()
        if n and what != "errores"
    ]
    if changes:
        ctx.console.success(t("docs.updated", changes=", ".join(changes)))
    else:
        ctx.console.success(t("docs.up_to_date"))
    if summary["errores"]:
        ctx.console.info(t("docs.unreadable", count=summary["errores"]))


@command("/docs", options=["reindex"])
def _docs(ctx: Context, argument: str) -> None:
    if argument.lower() == "reindex":
        _reindex(ctx)
        return
    if argument:
        ctx.console.error(t("docs.unknown", argument=argument))
        return

    rows = documents.indexados()
    if not rows:
        ctx.console.info(t("docs.empty"))
        return
    good = [r for r in rows if not r[2]]
    empty = [r for r in rows if r[2]]
    # A few without text: listed. Many (practice data...): one summary line, so
    # they don't bury the real notes.
    listed = good + (empty if len(empty) <= MAX_LISTED else [])

    tbl = table()
    tbl.add_column(t("docs.document"), style="text")
    tbl.add_column(t("docs.fragments"), justify="right", style="muted")
    for path, chunks, error in listed:
        reason = t(_ERRORS[error]) if error in _ERRORS else error
        tbl.add_row(path, f"[error]{reason}[/]" if error else str(chunks))
    ctx.console.show(tbl)

    if len(empty) > MAX_LISTED:
        # The folder with the most, to know what to exclude.
        folders = Counter(str(PurePosixPath(path).parent) for path, _, _ in empty)
        folder, count = folders.most_common(1)[0]
        ctx.console.info(t("docs.hidden", total=len(empty), count=count, folder=folder))
    total = sum(chunks for _, chunks, _ in good)
    ctx.console.info(t("docs.total", documents=len(good), fragments=total))
