"""Comandos para guardar, retomar y exportar conversaciones.

/save    guarda la conversación de ahora en data/conversaciones/.
/load    sin nombre, lista las guardadas; con nombre, la retoma.
/export  la pasa a un .md en Documentos/Echo/ para leerla o compartirla.

El trabajo de verdad (archivos, formato) está en echo/conversaciones.py.
"""

from rich.box import ROUNDED
from rich.table import Table

from echo import conversaciones
from echo.comandos import Contexto, comando
from echo.fechas import ahora


def _sin_guardar(ctx: Contexto) -> bool:
    """¿Hay mensajes en la conversación de ahora que no están guardados?"""
    return len(ctx.cerebro.historial) > ctx.guardados


def _cuando(momento) -> str:
    """'hoy 18:20', 'ayer 09:15' o '03/10 18:20'."""
    dias = (ahora().date() - momento.date()).days
    dia = {0: "hoy", 1: "ayer"}.get(dias, f"{momento:%d/%m}")
    return f"{dia} {momento:%H:%M}"


# ---------------------------------------------------------------- /save


@comando("/save", "Guarda la conversación para retomarla luego", uso="[nombre]")
def _save(ctx: Contexto, argumento: str) -> None:
    historial = ctx.cerebro.historial
    if not historial:
        ctx.consola.info("Todavía no hay nada que guardar.")
        return

    if argumento:  # con nombre
        titulo = argumento
        nombre = conversaciones.nombre_de_archivo(argumento)
        if (
            nombre != ctx.conversacion
            and conversaciones.existe(nombre)
            and not ctx.consola.confirmar(
                f"Ya hay una conversación guardada como «{nombre}». ¿La sustituyo?"
            )
        ):
            ctx.consola.info("No he guardado nada. Prueba con otro nombre.")
            return
    elif ctx.conversacion:  # ya estaba guardada: se actualiza
        nombre, titulo = ctx.conversacion, ctx.titulo
    else:  # sin nombre: el principio de mi primer mensaje, sin pisar otra
        titulo = conversaciones.titulo_automatico(historial)
        base = nombre = conversaciones.nombre_de_archivo(titulo)
        numero = 2
        while conversaciones.existe(nombre):
            nombre = f"{base}-{numero}"
            numero += 1

    try:
        conversaciones.guardar(nombre, titulo, historial)
    except OSError as error:
        ctx.consola.error(f"No he podido guardarla: {error}")
        return
    ctx.conversacion, ctx.titulo, ctx.guardados = nombre, titulo, len(historial)
    ctx.consola.exito(f"Conversación guardada como [acento]{nombre}[/].")
    ctx.consola.info(f"Retómala cuando quieras con /load {nombre}")


# ---------------------------------------------------------------- /load


def _listar(ctx: Contexto) -> None:
    guardadas = conversaciones.listar()
    if not guardadas:
        ctx.consola.info(
            "No hay conversaciones guardadas. Guarda la de ahora con /save."
        )
        return
    tabla = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    tabla.add_column("Nombre", style="acento", no_wrap=True)
    tabla.add_column("Título", style="texto")
    tabla.add_column("Guardada", style="tenue", no_wrap=True)
    tabla.add_column("Mensajes", justify="right", style="tenue")
    for g in guardadas:
        actual = " [tenue](abierta)[/]" if g.nombre == ctx.conversacion else ""
        tabla.add_row(g.nombre + actual, g.titulo, _cuando(g.guardada), str(g.mensajes))
    ctx.consola.mostrar(tabla)
    ctx.consola.info("Retoma una con /load <nombre> (Tab completa el nombre).")


@comando(
    "/load",
    "Retoma una conversación guardada (sin nombre, las lista)",
    uso="[nombre]",
    opciones=conversaciones.nombres,
)
def _load(ctx: Contexto, argumento: str) -> None:
    if not argumento:
        _listar(ctx)
        return
    nombre = conversaciones.buscar(argumento)
    if nombre is None:
        ctx.consola.error(f"No encuentro ninguna conversación «{argumento}».")
        ctx.consola.info("Escribe /load para ver las que hay.")
        return
    # Nunca se pierde una conversación sin querer.
    if (
        nombre != ctx.conversacion
        and _sin_guardar(ctx)
        and not ctx.consola.confirmar(
            "La conversación de ahora tiene mensajes sin guardar. ¿La cambio igualmente?"
        )
    ):
        ctx.consola.info("Me quedo con la de ahora. Puedes guardarla con /save.")
        return

    try:
        titulo, mensajes = conversaciones.cargar(nombre)
    except (OSError, ValueError) as error:
        ctx.consola.error(f"No he podido abrirla: {error}")
        return
    ctx.cerebro.historial = mensajes
    ctx.conversacion, ctx.titulo, ctx.guardados = nombre, titulo, len(mensajes)

    ctx.consola.exito(f"Retomada «{titulo}».")
    # Lo último que hablamos, para saber por dónde íbamos.
    turnos = conversaciones.turnos(mensajes)
    mio = next((t for r, t in reversed(turnos) if r == "user"), "")
    suyo = next((t for r, t in reversed(turnos) if r == "assistant"), "")
    if mio:
        corto = mio if len(mio) <= 200 else mio[:200] + "…"
        ctx.consola.mostrar(f"[acento]❯[/] [tenue]{corto}[/]")
    if suyo:
        ctx.consola.respuesta(suyo)


# ---------------------------------------------------------------- /export


@comando(
    "/export",
    "Exporta la conversación a Markdown (.md) en Documentos/Echo",
    uso="[nombre]",
    opciones=conversaciones.nombres,
)
def _export(ctx: Contexto, argumento: str) -> None:
    if argumento:  # una guardada
        nombre = conversaciones.buscar(argumento)
        if nombre is None:
            ctx.consola.error(f"No encuentro ninguna conversación «{argumento}».")
            ctx.consola.info("Escribe /load para ver las que hay.")
            return
        try:
            titulo, mensajes = conversaciones.cargar(nombre)
        except (OSError, ValueError) as error:
            ctx.consola.error(f"No he podido abrirla: {error}")
            return
    else:  # la de ahora
        mensajes = ctx.cerebro.historial
        titulo = ctx.titulo or conversaciones.titulo_automatico(mensajes)

    if not conversaciones.turnos(mensajes):
        ctx.consola.info("Todavía no hay nada que exportar.")
        return
    usuario = ctx.config.get("usuario", {}).get("nombre", "")
    try:
        archivo = conversaciones.exportar(titulo, mensajes, usuario)
    except OSError as error:
        ctx.consola.error(f"No he podido exportarla: {error}")
        return
    # Sin la ruta completa (C:/Users/...): basta con saber dónde buscarla.
    ctx.consola.exito(f"Exportada a [acento]Documentos/Echo/{archivo.name}[/]")
