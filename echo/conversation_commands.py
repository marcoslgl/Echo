"""Comandos para guardar, retomar y exportar conversaciones.

/save    guarda la conversación de ahora en data/conversaciones/.
/load    sin nombre, lista las guardadas; con nombre, la retoma.
/export  la pasa a un .md en Documentos/Echo/ para leerla o compartirla.

El trabajo de verdad (archivos, formato) está en echo/conversations.py.
"""

from rich.box import ROUNDED
from rich.table import Table

from echo import conversations
from echo.commands import Context, command
from echo.dates import ahora


def _sin_guardar(ctx: Context) -> bool:
    """¿Hay mensajes en la conversación de ahora que no están guardados?"""
    return len(ctx.brain.historial) > ctx.saved


def _cuando(momento) -> str:
    """'hoy 18:20', 'ayer 09:15' o '03/10 18:20'."""
    dias = (ahora().date() - momento.date()).days
    dia = {0: "hoy", 1: "ayer"}.get(dias, f"{momento:%d/%m}")
    return f"{dia} {momento:%H:%M}"


# ---------------------------------------------------------------- /save


@command("/save")
def _save(ctx: Context, argumento: str) -> None:
    historial = ctx.brain.historial
    if not historial:
        ctx.console.info("Todavía no hay nada que guardar.")
        return

    if argumento:  # con nombre
        titulo = argumento
        nombre = conversations.nombre_de_archivo(argumento)
        if (
            nombre != ctx.conversation
            and conversations.existe(nombre)
            and not ctx.console.confirm(
                f"Ya hay una conversación guardada como «{nombre}». ¿La sustituyo?"
            )
        ):
            ctx.console.info("No he guardado nada. Prueba con otro nombre.")
            return
    elif ctx.conversation:  # ya estaba guardada: se actualiza
        nombre, titulo = ctx.conversation, ctx.title
    else:  # sin nombre: el principio de mi primer mensaje, sin pisar otra
        titulo = conversations.titulo_automatico(historial)
        base = nombre = conversations.nombre_de_archivo(titulo)
        numero = 2
        while conversations.existe(nombre):
            nombre = f"{base}-{numero}"
            numero += 1

    try:
        conversations.guardar(nombre, titulo, historial)
    except OSError as error:
        ctx.console.error(f"No he podido guardarla: {error}")
        return
    ctx.conversation, ctx.title, ctx.saved = nombre, titulo, len(historial)
    ctx.console.success(f"Conversación guardada como [accent]{nombre}[/].")
    ctx.console.info(f"Retómala cuando quieras con /load {nombre}")


# ---------------------------------------------------------------- /load


def _listar(ctx: Context) -> None:
    guardadas = conversations.listar()
    if not guardadas:
        ctx.console.info(
            "No hay conversaciones guardadas. Guarda la de ahora con /save."
        )
        return
    tabla = Table(box=ROUNDED, border_style="muted", header_style="title")
    tabla.add_column("Nombre", style="accent", no_wrap=True)
    tabla.add_column("Título", style="text")
    tabla.add_column("Guardada", style="muted", no_wrap=True)
    tabla.add_column("Mensajes", justify="right", style="muted")
    for g in guardadas:
        actual = " [muted](abierta)[/]" if g.nombre == ctx.conversation else ""
        tabla.add_row(g.nombre + actual, g.titulo, _cuando(g.guardada), str(g.mensajes))
    ctx.console.show(tabla)
    ctx.console.info("Retoma una con /load <nombre> (Tab completa el nombre).")


@command("/load", options=conversations.nombres)
def _load(ctx: Context, argumento: str) -> None:
    if not argumento:
        _listar(ctx)
        return
    nombre = conversations.buscar(argumento)
    if nombre is None:
        ctx.console.error(f"No encuentro ninguna conversación «{argumento}».")
        ctx.console.info("Escribe /load para ver las que hay.")
        return
    # Nunca se pierde una conversación sin querer.
    if (
        nombre != ctx.conversation
        and _sin_guardar(ctx)
        and not ctx.console.confirm(
            "La conversación de ahora tiene mensajes sin guardar. ¿La cambio igualmente?"
        )
    ):
        ctx.console.info("Me quedo con la de ahora. Puedes guardarla con /save.")
        return

    try:
        titulo, mensajes = conversations.cargar(nombre)
    except (OSError, ValueError) as error:
        ctx.console.error(f"No he podido abrirla: {error}")
        return
    ctx.brain.historial = mensajes
    ctx.conversation, ctx.title, ctx.saved = nombre, titulo, len(mensajes)

    ctx.console.success(f"Retomada «{titulo}».")
    # Lo último que hablamos, para saber por dónde íbamos.
    turnos = conversations.turnos(mensajes)
    mio = next((t for r, t in reversed(turnos) if r == "user"), "")
    suyo = next((t for r, t in reversed(turnos) if r == "assistant"), "")
    if mio:
        corto = mio if len(mio) <= 200 else mio[:200] + "…"
        ctx.console.show(f"[accent]❯[/] [muted]{corto}[/]")
    if suyo:
        ctx.console.answer(suyo)


# ---------------------------------------------------------------- /export


@command("/export", options=conversations.nombres)
def _export(ctx: Context, argumento: str) -> None:
    if argumento:  # una guardada
        nombre = conversations.buscar(argumento)
        if nombre is None:
            ctx.console.error(f"No encuentro ninguna conversación «{argumento}».")
            ctx.console.info("Escribe /load para ver las que hay.")
            return
        try:
            titulo, mensajes = conversations.cargar(nombre)
        except (OSError, ValueError) as error:
            ctx.console.error(f"No he podido abrirla: {error}")
            return
    else:  # la de ahora
        mensajes = ctx.brain.historial
        titulo = ctx.title or conversations.titulo_automatico(mensajes)

    if not conversations.turnos(mensajes):
        ctx.console.info("Todavía no hay nada que exportar.")
        return
    usuario = ctx.config.get("user", {}).get("name", "")
    try:
        archivo = conversations.exportar(titulo, mensajes, usuario)
    except OSError as error:
        ctx.console.error(f"No he podido exportarla: {error}")
        return
    # Sin la ruta completa (C:/Users/...): basta con saber dónde buscarla.
    ctx.console.success(f"Exportada a [accent]Documentos/Echo/{archivo.name}[/]")
