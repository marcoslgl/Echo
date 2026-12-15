"""Commands to save, continue and export conversations.

/save    saves the current conversation in data/conversations/.
/load    without a name, lists the saved ones; with a name, continues it.
/export  turns it into a .md in Documents/Echo/ to read or share it.

The real work (files, format) is in echo/conversations.py.
"""

from echo import conversations
from echo.commands import Context, command, table
from echo.dates import now
from echo.language import t


def _unsaved(ctx: Context) -> bool:
    """Does the current conversation have messages that aren't saved?"""
    return len(ctx.brain.historial) > ctx.saved


def _when(moment) -> str:
    """'hoy 18:20', 'ayer 09:15' or '03/10 18:20'."""
    days = (now().date() - moment.date()).days
    day = {0: t("date.today"), 1: t("date.yesterday")}.get(days, f"{moment:%d/%m}")
    return f"{day} {moment:%H:%M}"


# ---------------------------------------------------------------- /save


@command("/save")
def _save(ctx: Context, argument: str) -> None:
    history = ctx.brain.historial
    if not history:
        ctx.console.info(t("save.nothing"))
        return

    if argument:  # with a name
        title = argument
        name = conversations.nombre_de_archivo(argument)
        if (
            name != ctx.conversation
            and conversations.existe(name)
            and not ctx.console.confirm(t("save.replace", name=name))
        ):
            ctx.console.info(t("save.not_saved"))
            return
    elif ctx.conversation:  # it was already saved: update it
        name, title = ctx.conversation, ctx.title
    else:  # no name: the start of the first message, without overwriting another
        title = conversations.titulo_automatico(history)
        base = name = conversations.nombre_de_archivo(title)
        number = 2
        while conversations.existe(name):
            name = f"{base}-{number}"
            number += 1

    try:
        conversations.guardar(name, title, history)
    except OSError as error:
        ctx.console.error(t("save.failed", error=error))
        return
    ctx.conversation, ctx.title, ctx.saved = name, title, len(history)
    ctx.console.success(t("save.done", name=name))
    ctx.console.info(t("save.continue", name=name))


# ---------------------------------------------------------------- /load


def _list(ctx: Context) -> None:
    saved = conversations.listar()
    if not saved:
        ctx.console.info(t("load.none"))
        return
    tbl = table()
    tbl.add_column(t("load.name"), style="accent", no_wrap=True)
    tbl.add_column(t("load.title"), style="text")
    tbl.add_column(t("load.saved"), style="muted", no_wrap=True)
    tbl.add_column(t("load.messages"), justify="right", style="muted")
    for s in saved:
        is_open = f" [muted]{t('load.open')}[/]" if s.nombre == ctx.conversation else ""
        tbl.add_row(s.nombre + is_open, s.titulo, _when(s.guardada), str(s.mensajes))
    ctx.console.show(tbl)
    ctx.console.info(t("load.how"))


@command("/load", options=conversations.nombres)
def _load(ctx: Context, argument: str) -> None:
    if not argument:
        _list(ctx)
        return
    name = conversations.buscar(argument)
    if name is None:
        ctx.console.error(t("load.not_found", name=argument))
        ctx.console.info(t("load.see_list"))
        return
    # A conversation is never lost by accident.
    if (
        name != ctx.conversation
        and _unsaved(ctx)
        and not ctx.console.confirm(t("load.unsaved"))
    ):
        ctx.console.info(t("load.kept"))
        return

    try:
        title, messages = conversations.cargar(name)
    except (OSError, ValueError) as error:
        ctx.console.error(t("load.failed", error=error))
        return
    ctx.brain.historial = messages
    ctx.conversation, ctx.title, ctx.saved = name, title, len(messages)

    ctx.console.success(t("load.done", title=title))
    # The last thing said, to know where things were.
    turns = conversations.turnos(messages)
    mine = next((text for r, text in reversed(turns) if r == "user"), "")
    theirs = next((text for r, text in reversed(turns) if r == "assistant"), "")
    if mine:
        short = mine if len(mine) <= 200 else mine[:200] + "…"
        ctx.console.show(f"[accent]❯[/] [muted]{short}[/]")
    if theirs:
        ctx.console.answer(theirs)


# ---------------------------------------------------------------- /export


@command("/export", options=conversations.nombres)
def _export(ctx: Context, argument: str) -> None:
    if argument:  # a saved one
        name = conversations.buscar(argument)
        if name is None:
            ctx.console.error(t("load.not_found", name=argument))
            ctx.console.info(t("load.see_list"))
            return
        try:
            title, messages = conversations.cargar(name)
        except (OSError, ValueError) as error:
            ctx.console.error(t("load.failed", error=error))
            return
    else:  # the current one
        messages = ctx.brain.historial
        title = ctx.title or conversations.titulo_automatico(messages)

    if not conversations.turnos(messages):
        ctx.console.info(t("export.nothing"))
        return
    user = ctx.config.get("user", {}).get("name", "")
    try:
        file = conversations.exportar(title, messages, user)
    except OSError as error:
        ctx.console.error(t("export.failed", error=error))
        return
    # Without the full path (C:/Users/...): knowing where to look is enough.
    ctx.console.success(t("export.done", file=file.name))
