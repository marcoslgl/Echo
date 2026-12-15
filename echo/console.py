"""La consola de Echo: todo lo que se ve en la terminal.

Usa dos librerías:
- rich: pinta colores, paneles, tablas y markdown.
- prompt_toolkit: la línea donde escribo, con autocompletado (Tab), historial
  (flechas arriba/abajo, guardado entre sesiones) y una barra de estado abajo.

El resto de Echo no usa print(): le pide a la consola que muestre las cosas.
Así el aspecto se cambia aquí sin tocar nada más.
"""

from collections.abc import Callable
from contextlib import contextmanager

from prompt_toolkit import PromptSession
from prompt_toolkit import prompt as preguntar
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer
from prompt_toolkit.filters import has_completions
from prompt_toolkit.history import FileHistory
from prompt_toolkit.key_binding import KeyBindings, merge_key_bindings
from prompt_toolkit.patch_stdout import patch_stdout
from prompt_toolkit.styles import Style
from rich.box import ROUNDED
from rich.console import Console, Group
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

from echo import language
from echo.config import DATA
from echo.keys import teclas_de_edicion
from echo.language import t

# Respuestas que cuentan como "sí" en una confirmación, en los dos idiomas
# (en inglés también vale "sí": así nadie dice que no sin querer).
RESPUESTAS_SI = ("s", "si", "sí", "vale", "ok", "claro", "y", "yes", "yeah", "sure")

ARCHIVO_HISTORIAL = DATA / "console_history.txt"

# ---------------------------------------------------------------- temas de color
# Cada tema es una paleta de colores en hexadecimal (#rrggbb).
# acento y acento2 se usan para el logo (degradado de uno a otro).
# Theme names up to v0.7 (still valid in config.local.yaml and /theme).
OLD_THEMES = {"violeta": "violet", "cian": "cyan", "verde": "green", "sobrio": "plain"}

TEMAS = {
    # Violeta y rosa (paleta Catppuccin Mocha)
    "violet": {
        "acento": "#cba6f7",
        "acento2": "#f5c2e7",
        "texto": "#cdd6f4",
        "tenue": "#7f849c",
        "borde": "#b4befe",
        "barra": "#313244",
        "exito": "#a6e3a1",
        "aviso": "#f9e2af",
        "error": "#f38ba8",
    },
    # Cian y ámbar, como el HUD de Jarvis
    "cyan": {
        "acento": "#22d3ee",
        "acento2": "#fbbf24",
        "texto": "#e0f2fe",
        "tenue": "#64748b",
        "borde": "#38bdf8",
        "barra": "#0f172a",
        "exito": "#4ade80",
        "aviso": "#fbbf24",
        "error": "#f87171",
    },
    # Verde fósforo de terminal antigua
    "green": {
        "acento": "#4ade80",
        "acento2": "#a3e635",
        "texto": "#d1fae5",
        "tenue": "#6b7280",
        "borde": "#22c55e",
        "barra": "#052e16",
        "exito": "#86efac",
        "aviso": "#fde047",
        "error": "#f87171",
    },
    # Grises con un solo acento azul
    "plain": {
        "acento": "#60a5fa",
        "acento2": "#93c5fd",
        "texto": "#e5e7eb",
        "tenue": "#6b7280",
        "borde": "#4b5563",
        "barra": "#1f2937",
        "exito": "#86efac",
        "aviso": "#fcd34d",
        "error": "#fca5a5",
    },
}

LOGO = """\
███████╗ ██████╗██╗  ██╗ ██████╗
██╔════╝██╔════╝██║  ██║██╔═══██╗
█████╗  ██║     ███████║██║   ██║
██╔══╝  ██║     ██╔══██║██║   ██║
███████╗╚██████╗██║  ██║╚██████╔╝
╚══════╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝"""

# Atajos de teclado: se muestran en la bienvenida y en /help.
# (tecla, qué hace)
ATAJOS = [
    ("Ctrl+Alt+Shift+E", "abrir Echo desde cualquier sitio"),
    ("Tab", "autocompletar y aceptar la opción marcada"),
    ("@ + Tab", "adjuntar un archivo al mensaje"),
    ("↑ / ↓", "historial, o moverse por el menú abierto"),
    ("→ / Ctrl+→", "aceptar la sugerencia en gris: una palabra / entera"),
    ("Ctrl+← / Ctrl+→", "saltar de palabra en palabra"),
    ("Ctrl+Retroceso", "borrar la palabra anterior"),
    ("Ctrl+A · Ctrl+Z", "seleccionar todo · deshacer"),
    ("Ctrl+C", "cortar una respuesta o borrar la línea"),
    ("Ctrl+C (vacío)", "cerrar Echo"),
]

# Qué se muestra mientras Echo usa cada herramienta ("consultando la agenda…").
# Si una herramienta no está aquí, se muestra "usando <nombre>".
ACCIONES = {
    "obtener_fecha_hora": "mirando el reloj",
    "estado_ordenador": "revisando el ordenador",
    "consultar_tiempo": "consultando el tiempo",
    "buscar_en_internet": "buscando en internet",
    "buscar_noticias": "buscando noticias",
    "buscar_en_documentos": "buscando en tus documentos",
    "recordar": "guardando en tu memoria",
    "olvidar": "buscando en tu memoria",
    "abrir_programa": "abriendo el programa",
    "abrir_web": "abriendo la web",
    "cerrar_programa": "cerrando el programa",
    "controlar_musica": "controlando la música",
    "que_suena": "mirando qué suena",
    "ajustar_volumen": "ajustando el volumen",
    "poner_en_spotify": "buscando en Spotify",
    "anadir_a_la_cola": "añadiendo a la cola",
    "poner_temporizador": "poniendo el temporizador",
    "crear_recordatorio": "apuntando el recordatorio",
    "ver_recordatorios": "mirando los recordatorios",
    "borrar_recordatorio": "borrando el recordatorio",
    "anadir_evento": "apuntando en la agenda",
    "ver_agenda": "consultando la agenda",
    "buscar_en_agenda": "buscando en la agenda",
    "borrar_evento": "borrando de la agenda",
    "crear_nota": "creando la nota",
    "anadir_a_nota": "añadiendo a la nota",
    "ver_notas": "mirando las notas",
    "leer_notas": "leyendo las notas",
    "quitar_de_nota": "editando la nota",
    "borrar_nota": "borrando la nota",
    "apagar_echo": "preparándome para apagarme",
}


def _degradado(color1: str, color2: str, pasos: int) -> list[str]:
    """Colores intermedios entre dos colores hex (para el logo)."""
    a = [int(color1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(color2[i : i + 2], 16) for i in (1, 3, 5)]
    colores = []
    for paso in range(pasos):
        t = paso / max(pasos - 1, 1)
        rgb = [round(x + (y - x) * t) for x, y in zip(a, b, strict=True)]
        colores.append("#" + "".join(f"{c:02x}" for c in rgb))
    return colores


class Consola:
    """Muestra cosas en la terminal y lee lo que escribo."""

    def __init__(
        self,
        config: dict,
        completador: Completer | None = None,
        barra: Callable[[], str] | None = None,
    ):
        ajustes = config.get("console", {})
        self.mostrar_herramientas = config.get("show_tools", False)
        self.consola = Console(
            highlight=False
        )  # highlight: no colorear números sueltos
        self._barra = barra
        self._estado = None  # la animación de "pensando…" cuando está activa

        ARCHIVO_HISTORIAL.parent.mkdir(exist_ok=True)
        self.sesion = PromptSession(
            history=FileHistory(str(ARCHIVO_HISTORIAL)),  # ↑/↓ entre sesiones
            auto_suggest=AutoSuggestFromHistory(),  # sugerencia en gris; → la acepta
            completer=completador,
            complete_while_typing=True,  # el menú sale solo al escribir "/"
            # Las de edición van después: si coinciden, mandan ellas (p. ej.
            # Ctrl+C con texto seleccionado copia en vez de borrar la línea).
            key_bindings=merge_key_bindings([self._teclas(), teclas_de_edicion()]),
            bottom_toolbar=self._texto_barra if barra else None,
            refresh_interval=5,  # refrescar la barra (recordatorios) cada 5 s
        )
        self.cambiar_tema(ajustes.get("theme", "violet"))

    # ------------------------------------------------------------ tema

    def cambiar_tema(self, nombre: str) -> bool:
        """Aplica un tema de TEMAS. Devuelve False si no existe."""
        nombre = OLD_THEMES.get(nombre, nombre)
        if nombre not in TEMAS:
            return False
        self.tema = nombre
        c = self.colores = TEMAS[nombre]
        # Estilos con nombre para rich: se usan como "[acento]texto[/]".
        # Ojo: fuera de los corchetes no se pueden combinar ("bold acento"
        # falla en header_style=...), por eso "titulo" ya trae la negrita.
        self.consola.push_theme(
            Theme(
                {
                    "acento": c["acento"],
                    "acento2": c["acento2"],
                    "titulo": f"bold {c['acento']}",
                    "tecla": f"bold {c['acento2']}",
                    "texto": c["texto"],
                    "tenue": c["tenue"],
                    "exito": c["exito"],
                    "aviso": c["aviso"],
                    "error": c["error"],
                    # Colores del markdown de las respuestas
                    "markdown.h1": f"bold {c['acento']}",
                    "markdown.h2": f"bold {c['acento']}",
                    "markdown.h3": f"bold {c['acento2']}",
                    "markdown.strong": f"bold {c['acento2']}",
                    "markdown.code": c["aviso"],
                    "markdown.item.bullet": c["acento"],
                    "markdown.item.number": c["acento"],
                    "markdown.link": c["borde"],
                }
            )
        )
        # Estilos para prompt_toolkit: la línea de entrada, el menú y la barra.
        self.sesion.style = Style.from_dict(
            {
                "simbolo": f"{c['acento']} bold",
                "": c["texto"],
                "auto-suggestion": c["tenue"],
                "completion-menu.completion": f"bg:{c['barra']} {c['texto']}",
                "completion-menu.completion.current": f"bg:{c['acento']} #11111b bold",
                "completion-menu.meta.completion": f"bg:{c['barra']} {c['tenue']}",
                "completion-menu.meta.completion.current": f"bg:{c['acento2']} #11111b",
                "bottom-toolbar": f"noreverse bg:{c['barra']} {c['tenue']}",
                "bottom-toolbar.acento": f"bg:{c['barra']} {c['acento']} bold",
            }
        )
        return True

    # ------------------------------------------------------------ entrada

    def _teclas(self) -> KeyBindings:
        """Atajos de la línea de entrada."""
        teclas = KeyBindings()

        @teclas.add("c-c")
        def _(evento):
            # Ctrl+C con texto escrito: borra la línea. Con la línea vacía: salir.
            buffer = evento.app.current_buffer
            if buffer.text:
                buffer.reset()
            else:
                evento.app.exit(exception=KeyboardInterrupt)

        # Con el menú de sugerencias abierto, las flechas se mueven por él (eso ya
        # lo hace prompt_toolkit) y Tab ACEPTA la opción marcada, en vez de pasar
        # a la siguiente. Sin el menú abierto, Tab funciona como siempre (lo abre).
        @teclas.add("tab", filter=has_completions)
        def _(evento):
            buffer = evento.app.current_buffer
            estado = buffer.complete_state
            elegida = estado.current_completion or estado.completions[0]
            buffer.apply_completion(elegida)
            # Si era una carpeta ("Escritorio/"), abrimos el menú otra vez con
            # lo que hay dentro, para seguir montando la ruta.
            if elegida.text.endswith("/"):
                buffer.start_completion(select_first=False)

        return teclas

    def _texto_barra(self):
        """Barra inferior: lo que devuelva la función 'barra' que me dan."""
        return [("class:bottom-toolbar.acento", " ◆ "), ("", self._barra() + " ")]

    def leer(self) -> str:
        """Espera a que escriba algo y lo devuelve (sin espacios a los lados).

        Lanza KeyboardInterrupt (Ctrl+C con la línea vacía) o EOFError (Ctrl+D).
        """
        self.consola.print()
        # patch_stdout: si salta un aviso mientras escribo, se muestra encima
        # sin borrar lo que llevo escrito. raw=True deja pasar los colores.
        with patch_stdout(raw=True):
            texto = self.sesion.prompt([("class:simbolo", "❯ ")])
        return texto.strip()

    def confirmar(self, pregunta: str) -> bool:
        """Me pregunta sí o no antes de una acción peligrosa."""
        # Si está la animación de "pensando…", la paramos para poder escribir.
        if self._estado:
            self._estado.stop()
        try:
            self.consola.print(
                f"[aviso]?[/] [bold texto]{pregunta}[/] [tenue]{t('si_no')}[/]"
            )
            # Un Intro sin nada (por ejemplo, uno pulsado de más) no cuenta como
            # respuesta: se vuelve a preguntar. Hasta que diga "sí", no se hace.
            respuesta = ""
            while not respuesta.strip():
                respuesta = preguntar(
                    [("class:simbolo", "  ❯ ")], style=self.sesion.style
                )
        except (KeyboardInterrupt, EOFError):
            respuesta = ""  # ante la duda, no
        finally:
            if self._estado:
                self._estado.start()
        si = respuesta.strip().lower() in RESPUESTAS_SI
        self.consola.print(
            f"  [exito]✓ {t('si')}[/]" if si else f"  [error]✗ {t('no')}[/]"
        )
        return si

    def elegir_idioma(self) -> None:
        """La primera vez que se abre Echo: elegir español o inglés.

        Se pregunta hasta que la respuesta se entienda (1, 2, "español",
        "english"...). Con Ctrl+C se queda el español, sin guardarlo: se
        volverá a preguntar la próxima vez.
        """
        self.consola.print()
        self.consola.print(f"[titulo]{t('elegir_idioma')}[/]")
        for numero, (codigo, nombre) in enumerate(language.IDIOMAS.items(), 1):
            self.consola.print(f"  [tecla]{numero}[/] {nombre}")
        codigo = None
        try:
            while codigo is None:
                codigo = language.leer_idioma(
                    preguntar([("class:simbolo", "  ❯ ")], style=self.sesion.style)
                )
        except (KeyboardInterrupt, EOFError):
            return
        language.cambiar(codigo)
        self.consola.print(f"  [exito]✓ {language.IDIOMAS[codigo]}[/]")

    # ------------------------------------------------------------ salida

    def bienvenida(self, modelo: str, saludo: str, detalle: str) -> None:
        """Logo con degradado y un saludo dentro de un panel."""
        lineas = LOGO.splitlines()
        colores = _degradado(
            self.colores["acento"], self.colores["acento2"], len(lineas)
        )
        logo = Text()
        for linea, color in zip(lineas, colores, strict=True):
            logo.append(linea + "\n", style=f"bold {color}")
        # Los atajos como "tecla  para qué sirve": en dos columnas si la ventana
        # es ancha y en una si es estrecha (para que no se partan las frases).
        por_fila = 2 if self.consola.width >= 120 else 1
        atajos = Table.grid(padding=(0, 2))
        for _ in range(por_fila):
            atajos.add_column(style="tecla", no_wrap=True)
            atajos.add_column(style="tenue", no_wrap=True)
        for i in range(0, len(ATAJOS), por_fila):
            fila = []
            for tecla, uso in ATAJOS[i : i + por_fila]:
                fila += [tecla, uso]
            atajos.add_row(*fila)

        contenido = Group(
            logo,
            Text.from_markup(f"[bold texto]{saludo}[/]"),
            Text.from_markup(f"[tenue]{detalle}[/]"),
            Text(),
            atajos,
            Text(),
            Text.from_markup(
                "[tenue]Escribe [acento]/help[/] para ver todos los comandos.[/]"
            ),
        )
        self.consola.print(
            Panel(
                contenido,
                box=ROUNDED,
                border_style=self.colores["borde"],
                subtitle=f"[tenue]{modelo}[/]",
                subtitle_align="right",
                padding=(1, 3),
            )
        )

    @contextmanager
    def pensando(self, texto: str = "pensando…"):
        """Animación con un texto ("pensando…") mientras algo tarda."""
        self._estado = self.consola.status(
            f"[tenue]{texto}[/]", spinner="dots", spinner_style=self.colores["acento"]
        )
        try:
            with self._estado:
                yield
        finally:
            self._estado = None

    def usando_herramienta(self, nombre: str, argumentos: dict) -> None:
        """Cambia el texto de la animación según la herramienta que usa Echo."""
        accion = ACCIONES.get(nombre, f"usando {nombre}")
        if self._estado:
            self._estado.update(f"[tenue]{accion}…[/]")
        if self.mostrar_herramientas:
            self.consola.print(f"  [tenue]⚙ {nombre} {argumentos or ''}[/]")

    def progreso(self, texto: str) -> None:
        """Cambia el texto de la animación ("indexando tema2.pdf…")."""
        if self._estado:
            self._estado.update(f"[tenue]{texto}…[/]")

    def respuesta(self, texto: str) -> None:
        """La respuesta de Echo, con formato markdown, dentro de un panel."""
        self.consola.print(
            Panel(
                Markdown(texto.strip() or "…"),
                box=ROUNDED,
                border_style=self.colores["borde"],
                title="[bold acento]Echo[/]",
                title_align="left",
                padding=(0, 1),
            )
        )

    def contenido(self, titulo: str, texto: str) -> None:
        """Un texto tal cual, sin formato (lo que he copiado...), en un panel.

        Text en vez de Markdown: así un "#" o un "*" del texto se ven como son.
        """
        self.consola.print(
            Panel(
                Text(texto.strip("\n")),
                box=ROUNDED,
                border_style=self.colores["borde"],
                title=f"[tenue]{titulo}[/]",
                title_align="left",
                padding=(0, 1),
            )
        )

    def aviso(self, texto: str) -> None:
        """Un recordatorio o temporizador que salta (puede llegar desde otro hilo)."""
        self.consola.print(
            Panel(
                f"[bold aviso]{texto}[/]",
                box=ROUNDED,
                border_style=self.colores["aviso"],
                title="[bold aviso]⏰ Aviso[/]",
                title_align="left",
                padding=(0, 1),
            )
        )

    def exito(self, texto: str) -> None:
        self.consola.print(f"[exito]✓[/] {texto}")

    def info(self, texto: str) -> None:
        self.consola.print(f"[tenue]{texto}[/]")

    def error(self, texto: str) -> None:
        self.consola.print(f"[error]✗ {texto}[/]")

    def mostrar(self, algo) -> None:
        """Muestra cualquier cosa de rich (tablas, paneles...). La usan los comandos."""
        self.consola.print(algo)

    def limpiar(self) -> None:
        self.consola.clear()
