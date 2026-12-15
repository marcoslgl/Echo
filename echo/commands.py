"""Comandos propios de Echo: lo que escribo empezando por "/".

A diferencia de las herramientas, los comandos NO pasan por el modelo: los
ejecuta el código directamente, así que son instantáneos y siempre exactos.

Cómo añadir un comando: una función con el decorador @comando, que recibe el
Contexto (consola, cerebro y configuración) y el texto que va detrás del
comando ("/theme verde" -> "verde"). Si devuelve True, Echo se cierra.
"""

import difflib
from collections.abc import Callable
from dataclasses import dataclass, field

from prompt_toolkit.completion import Completer, Completion
from rich.box import ROUNDED
from rich.table import Table

from echo import language
from echo.console import ATAJOS, TEMAS
from echo.dates import sin_tildes
from echo.language import t


@dataclass
class Contexto:
    """Lo que necesitan los comandos para trabajar."""

    consola: object  # echo.console.Consola
    cerebro: object  # echo.brain.Cerebro
    config: dict
    # La conversación guardada que tengo abierta (/save, /load), si hay alguna,
    # y cuántos mensajes tenía al guardarla: si hay más, hay algo sin guardar.
    conversacion: str | None = None
    titulo: str = ""
    guardados: int = 0


@dataclass
class Comando:
    nombre: str  # con la barra: "/help"
    descripcion: str
    funcion: Callable[[Contexto, str], bool | None]
    uso: str = ""  # cómo se escribe el argumento, p. ej. "[nombre]"
    # Para autocompletar el argumento: una lista, o una función que la devuelve
    # (por ejemplo los títulos de mis notas, que cambian).
    opciones: list[str] | Callable[[], list[str]] = field(default_factory=list)


# Todos los comandos registrados: "/help" -> Comando
COMANDOS: dict[str, Comando] = {}


def comando(nombre: str, descripcion: str, uso: str = "", opciones=None):
    """Decorador que registra una función como comando de Echo."""

    def registrar(funcion):
        COMANDOS[nombre] = Comando(nombre, descripcion, funcion, uso, opciones or [])
        return funcion

    return registrar


# Los comandos se llamaban en español hasta la v0.3.0. Si escribo uno antiguo
# (por ejemplo desde el historial con ↑), Echo me dice el nombre nuevo.
NOMBRES_ANTIGUOS = {
    "/ayuda": "/help",
    "/olvidar": "/forget",
    "/limpiar": "/clear",
    "/herramientas": "/tools",
    "/modelo": "/model",
    "/tema": "/theme",
    "/salir": "/exit",
    "/agenda": "/calendar",
    "/recordatorios": "/reminders",
    "/notas": "/notes",
    "/tiempo": "/weather",
}


# Otros nombres que valen igual, sin aviso (para quien lo busque en español).
ALIAS = {"/idioma": "/language"}


def ejecutar_comando(texto: str, contexto: Contexto) -> bool:
    """Ejecuta "/comando argumentos". Devuelve True si hay que cerrar Echo."""
    nombre, _, argumento = texto.strip().partition(" ")
    nombre = ALIAS.get(nombre.lower(), nombre.lower())
    if nombre in NOMBRES_ANTIGUOS:
        # Un comando de cuando estaban en español: avisamos y lo ejecutamos igual.
        nuevo = NOMBRES_ANTIGUOS[nombre]
        contexto.consola.info(f"{nombre} ahora se llama [acento]{nuevo}[/].")
        nombre = nuevo
    cmd = COMANDOS.get(nombre)
    if cmd is None:
        # ¿Lo ha dejado a medias ("/cal")? Todos los que empiezan así. Si no,
        # ¿se ha equivocado al escribirlo? El más parecido.
        parecidos = [c for c in COMANDOS if c.startswith(nombre)] or (
            difflib.get_close_matches(nombre, COMANDOS, n=1)
        )
        opciones = " o ".join(f"[acento]{c}[/]" for c in parecidos)
        pista = f" ¿Querías decir {opciones}?" if parecidos else ""
        contexto.consola.error(f"No conozco el comando {nombre}.")
        if pista:
            contexto.consola.info(pista.strip())
        contexto.consola.info("Escribe /help para ver todos.")
        return False
    return bool(cmd.funcion(contexto, argumento.strip()))


class CompletadorComandos(Completer):
    """Autocompletado con Tab: nombres de comandos y, después, sus opciones."""

    def get_completions(self, documento, _evento):
        texto = documento.text_before_cursor
        if not texto.startswith("/"):
            return  # texto normal para el modelo: nada que completar
        if " " not in texto:
            # Completar el nombre del comando, con su descripción al lado.
            for cmd in COMANDOS.values():
                if cmd.nombre.startswith(texto.lower()):
                    yield Completion(
                        cmd.nombre,
                        start_position=-len(texto),
                        display_meta=cmd.descripcion,
                    )
            return
        # Completar el argumento ("/theme v" -> "violeta").
        nombre, _, argumento = texto.partition(" ")
        cmd = COMANDOS.get(nombre.lower())
        if cmd:
            opciones = cmd.opciones() if callable(cmd.opciones) else cmd.opciones
            buscado = sin_tildes(argumento.lower())
            for opcion in opciones:
                # Sin importar tildes ni mayúsculas: "proxima" encuentra "próxima".
                if sin_tildes(opcion.lower()).startswith(buscado):
                    yield Completion(opcion, start_position=-len(argumento))


# ---------------------------------------------------------------- los comandos


@comando("/help", "Muestra los comandos y atajos")
def _ayuda(ctx: Contexto, _argumento: str) -> None:
    tabla = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    tabla.add_column("Comando", style="acento", no_wrap=True)
    tabla.add_column("Qué hace", style="texto")
    for cmd in COMANDOS.values():
        uso = f" [tenue]{cmd.uso}[/]" if cmd.uso else ""
        tabla.add_row(cmd.nombre + uso, cmd.descripcion)
    ctx.consola.mostrar(tabla)

    atajos = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    atajos.add_column("Atajo", style="acento2", no_wrap=True)
    atajos.add_column("Qué hace", style="texto")
    for tecla, uso in ATAJOS:
        atajos.add_row(tecla, uso[0].upper() + uso[1:])
    ctx.consola.mostrar(atajos)
    ctx.consola.info("Para todo lo demás, escríbeme normal: «¿qué tengo esta semana?»")


@comando("/forget", "Borra la conversación y empieza de cero")
def _olvidar(ctx: Contexto, _argumento: str) -> None:
    ctx.cerebro.olvidar()
    ctx.conversacion, ctx.titulo, ctx.guardados = None, "", 0
    ctx.consola.exito("Conversación borrada. Empezamos de cero.")


@comando("/clear", "Limpia la pantalla (no borra la conversación)")
def _limpiar(ctx: Contexto, _argumento: str) -> None:
    ctx.consola.limpiar()


@comando("/tools", "Lista lo que Echo sabe hacer")
def _herramientas(ctx: Contexto, _argumento: str) -> None:
    from echo.tools import HERRAMIENTAS

    tabla = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    tabla.add_column("Herramienta", style="acento", no_wrap=True)
    tabla.add_column("Qué hace", style="texto")
    tabla.add_column("Confirma", justify="center", style="aviso")
    for nombre, funcion in HERRAMIENTAS.items():
        # Del docstring, solo la primera frase.
        descripcion = (funcion.__doc__ or "").strip().split(". ")[0].rstrip(".")
        confirma = "✓" if hasattr(funcion, "pregunta_confirmacion") else ""
        tabla.add_row(nombre, descripcion, confirma)
    ctx.consola.mostrar(tabla)
    ctx.consola.info(
        f"{len(HERRAMIENTAS)} herramientas. Algunas piden confirmación por dentro "
        "(p. ej. forzar el cierre de un programa)."
    )


@comando("/model", "Muestra el modelo, su memoria y si está cargado")
def _modelo(ctx: Contexto, _argumento: str) -> None:
    cerebro = ctx.cerebro
    tabla = Table(box=ROUNDED, border_style="tenue", show_header=False)
    tabla.add_column(style="acento")
    tabla.add_column(style="texto")
    tabla.add_row("Modelo", cerebro.modelo)
    tabla.add_row("Contexto", f"{cerebro.contexto} tokens")
    tabla.add_row(
        "Mensajes en memoria", f"{len(cerebro.historial)} de {cerebro.historial_max}"
    )
    try:
        cargados = cerebro.cliente.ps().models
        mio = next((m for m in cargados if m.model == cerebro.modelo), None)
        if mio:
            gpu = mio.size_vram / mio.size * 100 if mio.size else 0
            tabla.add_row(
                "Estado", f"cargado · {mio.size / 1e9:.1f} GB · {gpu:.0f} % en GPU"
            )
        else:
            tabla.add_row("Estado", "descargado (se carga con la próxima pregunta)")
    except Exception:  # noqa: BLE001 (si Ollama no responde, solo no mostramos el estado)
        tabla.add_row("Estado", "[error]Ollama no responde[/]")
    ctx.consola.mostrar(tabla)


@comando(
    "/theme",
    "Cambia los colores (solo esta sesión)",
    uso="[nombre]",
    opciones=list(TEMAS),
)
def _tema(ctx: Contexto, argumento: str) -> None:
    if not argumento:
        for nombre, colores in TEMAS.items():
            muestra = " ".join(
                f"[{colores[c]}]██[/]" for c in ("acento", "acento2", "borde", "aviso")
            )
            actual = " [tenue](actual)[/]" if nombre == ctx.consola.tema else ""
            ctx.consola.mostrar(f"  {muestra}  [texto]{nombre}[/]{actual}")
        ctx.consola.info(
            "Usa /theme <nombre>. Para que sea el de siempre: consola.tema en config.local.yaml"
        )
        return
    if ctx.consola.cambiar_tema(argumento.lower()):
        ctx.consola.exito(f"Tema {argumento.lower()} aplicado.")
    else:
        ctx.consola.error(
            f"No hay ningún tema «{argumento}». Opciones: {', '.join(TEMAS)}."
        )


@comando(
    "/language",
    "Cambia el idioma de Echo (español o inglés)",
    uso="[español|english]",
    opciones=["español", "english"],
)
def _idioma(ctx: Contexto, argumento: str) -> None:
    if not argumento:
        ctx.consola.info(t("idioma_uso", idioma=t(f"nombre_{language.actual()}")))
        return
    codigo = language.leer_idioma(argumento)
    if codigo is None:
        ctx.consola.error(t("idioma_no_entiendo"))
    elif codigo == language.actual():
        ctx.consola.info(t("idioma_ya", idioma=t(f"nombre_{codigo}")))
    else:
        language.cambiar(codigo)
        ctx.consola.exito(t("idioma_cambiado", idioma=t(f"nombre_{codigo}")))


# Más comandos en otros archivos: al importarlos se registran con @comando.
# Va aquí abajo porque esos archivos usan el decorador definido arriba, y
# antes de /exit para que /exit salga el último en /help y al pulsar Tab.
from echo import (  # noqa: F401
    conversation_commands,
    direct_commands,
    document_commands,
    memory_commands,
)


@comando("/exit", "Cierra Echo")
def _salir(_ctx: Contexto, _argumento: str) -> bool:
    return True
