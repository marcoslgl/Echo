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
_ERRORS = {documents.NO_TEXT: "docs.no_text", documents.TOO_SHORT: "docs.too_short"}


def _reindex(ctx: Context) -> None:
    with ctx.console.thinking(t("docs.checking")):
        try:
            summary = documents.sync(
                report=lambda path: ctx.console.progress(t("docs.indexing", file=path))
            )
        except Exception as error:  # noqa: BLE001 (Ollama closed...: say so and carry on)
            ctx.console.error(t("docs.failed", error=error))
            return
    changes = [
        t(f"docs.{what}", count=n)
        for what, n in summary.items()
        if n and what != "errors"
    ]
    if changes:
        ctx.console.success(t("docs.updated", changes=", ".join(changes)))
    else:
        ctx.console.success(t("docs.up_to_date"))
    if summary["errors"]:
        ctx.console.info(t("docs.unreadable", count=summary["errors"]))


@command("/docs", options=["reindex"])
def _docs(ctx: Context, argument: str) -> None:
    if argument.lower() == "reindex":
        _reindex(ctx)
        return
    if argument:
        ctx.console.error(t("docs.unknown", argument=argument))
        return

    rows = documents.indexed()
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
        if error in _ERRORS:
            reason = t(_ERRORS[error])
        elif error and error.startswith(documents.UNREADABLE):
            reason = t(
                "docs.unreadable_file", error=error.removeprefix(documents.UNREADABLE)
            )
        else:
            reason = error
        tbl.add_row(path, f"[error]{reason}[/]" if error else str(chunks))
    ctx.console.show(tbl)

    if len(empty) > MAX_LISTED:
        # The folder with the most, to know what to exclude.
        folders = Counter(str(PurePosixPath(path).parent) for path, _, _ in empty)
        folder, count = folders.most_common(1)[0]
        ctx.console.info(t("docs.hidden", total=len(empty), count=count, folder=folder))
    total = sum(chunks for _, chunks, _ in good)
    ctx.console.info(t("docs.total", documents=len(good), fragments=total))
