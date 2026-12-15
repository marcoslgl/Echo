"""The /memory command: what Echo remembers about the user (from echo/memory.py).

To add or remove memories, the user asks Echo: "recuerda que...", "olvida lo
de..." (forgetting asks for confirmation).
"""

from echo import memory
from echo.commands import Context, command, table
from echo.language import t


@command("/memory")
def _memory(ctx: Context, _argument: str) -> None:
    memories = memory.every_memory()
    if not memories:
        ctx.console.info(t("memory.none"))
        return
    tbl = table()
    tbl.add_column(t("memory.memory"), style="text")
    tbl.add_column(t("memory.since"), style="muted", no_wrap=True)
    for m in memories:
        tbl.add_row(m.text, f"{m.date:%d/%m/%Y}")
    ctx.console.show(tbl)
    count = (
        t("memory.one") if len(memories) == 1 else t("memory.many", count=len(memories))
    )
    ctx.console.info(t("memory.how_to_forget", count=count))
