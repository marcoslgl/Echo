"""Comandos directos: datos y cuentas al instante, sin pasar por el modelo.

/calendar, /reminders, /notes y /weather leen los mismos datos que las
herramientas, pero los pinta el código en tablas: son inmediatos y exactos.
Para cambiar algo (apuntar, borrar...) se le sigue pidiendo a Echo.
"""

import re
from contextlib import suppress
from datetime import date, datetime

from rich.box import ROUNDED
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from echo.commands import Contexto, comando
from echo.config import RAIZ
from echo.dates import DIAS, MESES, ahora
from echo.tools import (
    calculator,
    calendar,
    clipboard,
    conversions,
    notes,
    reminders,
    weather,
)


def _tabla(*columnas: str) -> Table:
    """Tabla con el estilo de Echo."""
    tabla = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    for columna in columnas:
        tabla.add_column(columna)
    return tabla


def _dia_corto(fecha: date) -> str:
    """'hoy', 'mañana' o 'jueves 15 oct'."""
    diferencia = (fecha - ahora().date()).days
    if diferencia == 0:
        return "[bold acento2]hoy[/]"
    if diferencia == 1:
        return "[acento2]mañana[/]"
    return f"{DIAS[fecha.weekday()]} {fecha.day} {MESES[fecha.month - 1][:3]}"


def _cuanto_falta(momento: datetime) -> str:
    """'en 5 min', 'en 2 h 10 min', 'en 3 días'."""
    minutos = max(0, round((momento - ahora()).total_seconds() / 60))
    if minutos < 60:
        return f"en {minutos} min"
    if minutos < 24 * 60:
        horas, resto = divmod(minutos, 60)
        return f"en {horas} h {resto} min" if resto else f"en {horas} h"
    dias = round(minutos / (24 * 60))
    return "en 1 día" if dias == 1 else f"en {dias} días"


# ---------------------------------------------------------------- /calendar


@comando(
    "/calendar",
    "Tu agenda (sin nada: los próximos 7 días)",
    uso="[periodo]",
    opciones=calendar.PERIODOS,
)
def _agenda(ctx: Contexto, periodo: str) -> None:
    resultado = calendar.eventos_del_periodo(periodo)
    if resultado is None:
        ctx.consola.error(f"No entiendo el periodo «{periodo}».")
        ctx.consola.info(
            "Prueba con: " + ", ".join(calendar.PERIODOS) + ", o un día (lunes, 15/10)."
        )
        return
    eventos, _desde, hasta = resultado
    titulo = periodo or f"próximos {calendar.DIAS_POR_DEFECTO} días"

    if not eventos:
        ctx.consola.info(f"Nada en la agenda ({titulo}).")
        siguiente = calendar.siguiente_evento_despues(hasta)
        if siguiente:
            ctx.consola.info(f"Lo siguiente: {calendar.describir_evento(siguiente)}.")
        return

    tabla = _tabla("Día", "Hora", "Qué")
    tabla.title = f"[titulo]Agenda · {titulo}[/]"
    for evento in eventos:
        tabla.add_row(
            _dia_corto(date.fromisoformat(evento["fecha"])),
            evento["hora"] or "[tenue]todo el día[/]",
            f"[texto]{evento['titulo']}[/]",
        )
    ctx.consola.mostrar(tabla)


# ---------------------------------------------------------------- /reminders


@comando("/reminders", "Recordatorios y temporizadores pendientes")
def _recordatorios(ctx: Contexto, _argumento: str) -> None:
    lista = reminders.pendientes()
    if not lista:
        ctx.consola.info("No tienes recordatorios pendientes.")
        return
    tabla = _tabla("Cuándo", "Falta", "Qué")
    tabla.title = "[titulo]Recordatorios[/]"
    for momento, texto in lista:
        tabla.add_row(
            f"{_dia_corto(momento.date())} {momento:%H:%M}",
            f"[aviso]{_cuanto_falta(momento)}[/]",
            f"[texto]{texto}[/]",
        )
    ctx.consola.mostrar(tabla)


# ---------------------------------------------------------------- /notes


def _titulos_de_notas() -> list[str]:
    """Para autocompletar /notes con los títulos de mis notas."""
    return [n["titulo"] for n in notes.todas_las_notas()]


@comando(
    "/notes",
    "Tus notas (con un nombre: esa nota entera)",
    uso="[nombre]",
    opciones=_titulos_de_notas,
)
def _notas(ctx: Contexto, titulo: str) -> None:
    if not titulo:
        todas = notes.todas_las_notas()
        if not todas:
            ctx.consola.info("No tienes notas. Pídeselo a Echo: «apunta que...».")
            return
        tabla = _tabla("Nota", "Contenido", "Cambiada")
        tabla.title = "[titulo]Notas[/]"
        for nota in todas:
            lineas = nota["lineas"]
            resumen = " · ".join(lineas[:3]) + (
                f" [tenue](+{len(lineas) - 3})[/]" if len(lineas) > 3 else ""
            )
            tabla.add_row(
                f"[acento]{nota['titulo']}[/]",
                f"[texto]{resumen or '[tenue]vacía[/]'}[/]",
                _dia_corto(date.fromisoformat(nota["modificada"])),
            )
        ctx.consola.mostrar(tabla)
        ctx.consola.info(
            "Escribe /notes <nombre> para ver una entera (Tab completa el nombre)."
        )
        return

    encontradas = notes.notas_con_titulo(titulo)
    if not encontradas:
        ctx.consola.error(f"No tienes ninguna nota llamada «{titulo}».")
        return
    for nota in encontradas:
        contenido = Text()
        for i, linea in enumerate(nota["lineas"]):
            if i:
                contenido.append("\n")
            contenido.append("• ", style="acento").append(linea, style="texto")
        if not nota["lineas"]:
            contenido.append("(vacía)", style="tenue")
        ctx.consola.mostrar(
            Panel(
                contenido,
                box=ROUNDED,
                border_style=ctx.consola.colores["borde"],
                title=f"[titulo]{nota['titulo']}[/]",
                title_align="left",
                padding=(0, 1),
            )
        )


# ---------------------------------------------------------------- /weather

# Un icono por tipo de tiempo. Son emojis "anchos" de verdad (sin el
# modificador invisible), para que las columnas de la tabla no se descuadren.
ICONOS = [
    ((0,), "🌞"),
    ((1, 2, 3), "⛅"),
    ((45, 48), "🌁"),
    ((51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82), "☔"),
    ((71, 73, 75, 77, 85, 86), "⛄"),
    ((95, 96, 99), "⚡"),
]


def _icono(codigo: int) -> str:
    return next((icono for codigos, icono in ICONOS if codigo in codigos), "⛅")


@comando("/weather", "El tiempo de hoy y los próximos días", uso="[ciudad]")
def _tiempo(ctx: Contexto, ciudad: str) -> None:
    with ctx.consola.pensando("consultando el tiempo…"):
        try:
            datos = weather.pronostico(ciudad, 3)
        except OSError:  # sin internet o Open-Meteo caído
            datos = "No puedo conectar con el servicio del tiempo. ¿Hay internet?"
    if isinstance(datos, str):
        ctx.consola.error(datos)
        return

    actual = datos["actual"]
    codigo = actual["weather_code"]
    ctx.consola.mostrar(
        f"\n  {_icono(codigo)}  [bold texto]{datos['lugar']}[/] [tenue]ahora:[/] "
        f"[texto]{weather.describir(codigo)}, [bold acento2]{round(actual['temperature_2m'])}°[/][/] "
        f"[tenue](sensación {round(actual['apparent_temperature'])}°, "
        f"viento {round(actual['wind_speed_10m'])} km/h)[/]"
    )

    diario = datos["diario"]
    tabla = _tabla("Día", "", "Cielo", "Mín", "Máx", "Lluvia")
    for i, fecha in enumerate(diario["time"]):
        lluvia = diario["precipitation_probability_max"][i] or 0
        color_lluvia = "aviso" if lluvia >= 50 else "tenue"
        tabla.add_row(
            _dia_corto(date.fromisoformat(fecha)),
            _icono(diario["weather_code"][i]),
            f"[texto]{weather.describir(diario['weather_code'][i])}[/]",
            f"[acento]{round(diario['temperature_2m_min'][i])}°[/]",
            f"[acento2]{round(diario['temperature_2m_max'][i])}°[/]",
            f"[{color_lluvia}]{lluvia} %[/]",
        )
    ctx.consola.mostrar(tabla)


# ---------------------------------------------------------------- /calc y /convert


@comando("/calc", "Calculadora al instante: /calc 1250 * 21%", uso="<cuenta>")
def _calc(ctx: Contexto, expresion: str) -> None:
    if not expresion:
        ctx.consola.info("Escribe la cuenta detrás: /calc (1200 - 350) * 1,21")
        return
    resultado = calculator.calcular_texto(expresion)
    if " = " not in resultado:  # no se ha podido calcular: es un mensaje de error
        ctx.consola.error(resultado)
        return
    cuenta, valor = resultado.rsplit(" = ", 1)
    ctx.consola.mostrar(f"  [texto]{cuenta}[/] [tenue]=[/] [bold acento2]{valor}[/]")


# "3 millas a km", "100 F en C", "50 usd to eur"
_CONVERSION = re.compile(
    r"^\s*([\d.,]+)\s*(.+?)\s+(?:a|en|to)\s+(.+?)\s*$", re.IGNORECASE
)


@comando(
    "/convert",
    "Convierte unidades o monedas: /convert 3 millas a km",
    uso="<cantidad> <de> a <a>",
)
def _convert(ctx: Contexto, texto: str) -> None:
    partes = _CONVERSION.match(texto)
    if not partes:
        ctx.consola.info(
            "Así: /convert 3 millas a km · /convert 100 F a C · /convert 50 dólares a euros"
        )
        return
    cantidad, de, a = partes.groups()
    with ctx.consola.pensando("convirtiendo…"):  # las monedas tardan un poco (internet)
        resultado = conversions.convertir(cantidad, de, a)
    if " = " not in resultado:
        ctx.consola.error(resultado)
        return
    origen, destino = resultado.split(" = ", 1)
    destino, _, nota = destino.partition(" (")
    ctx.consola.mostrar(f"  [texto]{origen}[/] [tenue]=[/] [bold acento2]{destino}[/]")
    if nota:
        ctx.consola.info(f"  ({nota}")


# ---------------------------------------------------------------- /copy


@comando("/copy", "Copia la última respuesta de Echo al portapapeles")
def _copy(ctx: Contexto, _argumento: str) -> None:
    # La última respuesta con texto (los turnos con herramientas guardan
    # también mensajes vacíos del modelo pidiendo la herramienta).
    ultima = next(
        (
            m["content"]
            for m in reversed(ctx.cerebro.historial)
            if m["role"] == "assistant" and (m["content"] or "").strip()
        ),
        None,
    )
    if ultima is None:
        ctx.consola.info("Todavía no hay ninguna respuesta que copiar.")
        return
    try:
        clipboard.copiar(ultima.strip())
    except clipboard.ErrorPortapapeles as error:
        ctx.consola.error(f"No he podido copiar: {error}.")
        return
    ctx.consola.exito(
        f"Copiada la última respuesta ({len(ultima.strip())} caracteres). Pégala con Ctrl+V."
    )


# ---------------------------------------------------------------- /morning


def _linea_tiempo() -> str:
    """'🌞 Madrid: despejado, 19° ahora · hoy 6°–18° · lluvia 10 %'."""
    try:
        datos = weather.pronostico("", 3)
    except OSError:  # sin internet: el resto del resumen sale igual
        return "[tenue]No puedo consultar el tiempo ahora (¿hay internet?).[/]"
    if isinstance(datos, str):
        return f"[tenue]{datos}[/]"
    actual, diario = datos["actual"], datos["diario"]
    lluvia = diario["precipitation_probability_max"][0] or 0
    color_lluvia = "aviso" if lluvia >= 50 else "tenue"
    return (
        f"{_icono(actual['weather_code'])}  [bold texto]{datos['lugar']}[/]: "
        f"[texto]{weather.describir(actual['weather_code'])}, "
        f"[bold acento2]{round(actual['temperature_2m'])}°[/] ahora[/] [tenue]·[/] "
        f"[texto]hoy [acento]{round(diario['temperature_2m_min'][0])}°[/]–"
        f"[acento2]{round(diario['temperature_2m_max'][0])}°[/][/] [tenue]·[/] "
        f"[{color_lluvia}]lluvia {lluvia} %[/]"
    )


def _lineas_agenda(periodo: str) -> list[str]:
    """Los eventos de 'hoy' o 'mañana', una línea cada uno."""
    eventos, _desde, _hasta = calendar.eventos_del_periodo(periodo)
    return [
        # Ancho fijo, para que "todo el día" no descuadre las horas.
        f"  [acento]{(e['hora'] or 'todo el día'):<11}[/]  [texto]{e['titulo']}[/]"
        for e in eventos
    ]


def resumen_del_dia(nombre: str = "") -> tuple[str, str]:
    """(título, texto) de /morning: tiempo, agenda y recordatorios de hoy, y mañana."""
    hoy = ahora()
    partes = [_linea_tiempo(), ""]

    partes.append("[titulo]Hoy en la agenda[/]")
    agenda_hoy = _lineas_agenda("hoy")
    if agenda_hoy:
        partes += agenda_hoy
    else:
        partes.append("  [tenue]Nada apuntado.[/]")
        siguiente = calendar.siguiente_evento_despues(hoy.date())
        if siguiente:
            partes.append(
                f"  [tenue]Lo siguiente: {calendar.describir_evento(siguiente)}.[/]"
            )

    partes += ["", "[titulo]Recordatorios de hoy[/]"]
    de_hoy = [(m, t) for m, t in reminders.pendientes() if m.date() == hoy.date()]
    if de_hoy:
        partes += [
            f"  [acento]{m:%H:%M}{'':<6}[/]  [texto]{t}[/] [aviso]({_cuanto_falta(m)})[/]"
            for m, t in de_hoy
        ]
    else:
        partes.append("  [tenue]Ninguno.[/]")

    manana = _lineas_agenda("mañana")
    if manana:
        partes += ["", "[titulo]Mañana[/]", *manana]

    saludo = f"Buenos días, {nombre}" if nombre and hoy.hour < 14 else "Tu día"
    fecha = f"{DIAS[hoy.weekday()]} {hoy.day} de {MESES[hoy.month - 1]}"
    return f"☀ {saludo} · {fecha}", "\n".join(partes)


# Qué día se enseñó el resumen por última vez (para no repetirlo al abrir Echo).
ULTIMO_RESUMEN = RAIZ / "data" / "ultimo_morning.txt"


def toca_resumen(config: dict) -> bool:
    """¿Hay que enseñar /morning al abrir Echo? Por la mañana, una vez al día."""
    ajustes = config.get("morning", {})
    if not ajustes.get("al_abrir", True) or ahora().hour >= ajustes.get("hasta", 13):
        return False
    try:
        return (
            ULTIMO_RESUMEN.read_text(encoding="utf-8").strip()
            != ahora().date().isoformat()
        )
    except OSError:
        return True  # nunca se ha enseñado


@comando("/morning", "Tu día: el tiempo, la agenda y los recordatorios de hoy")
def _morning(ctx: Contexto, _argumento: str) -> None:
    # Si lo pido a mano por la mañana, tampoco sale solo al volver a abrir Echo.
    with suppress(OSError):
        ULTIMO_RESUMEN.parent.mkdir(exist_ok=True)
        ULTIMO_RESUMEN.write_text(ahora().date().isoformat(), encoding="utf-8")
    nombre = ctx.config.get("usuario", {}).get("nombre", "")
    with ctx.consola.pensando("preparando tu día…"):
        titulo, texto = resumen_del_dia(nombre)
    ctx.consola.mostrar(
        Panel(
            texto,
            box=ROUNDED,
            border_style=ctx.consola.colores["borde"],
            title=f"[titulo]{titulo}[/]",
            title_align="left",
            padding=(1, 2),
        )
    )
