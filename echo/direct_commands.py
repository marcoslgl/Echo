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

from echo.commands import Context, command
from echo.config import DATA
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
    tabla = Table(box=ROUNDED, border_style="muted", header_style="title")
    for columna in columnas:
        tabla.add_column(columna)
    return tabla


def _dia_corto(fecha: date) -> str:
    """'hoy', 'mañana' o 'jueves 15 oct'."""
    diferencia = (fecha - ahora().date()).days
    if diferencia == 0:
        return "[bold accent2]hoy[/]"
    if diferencia == 1:
        return "[accent2]mañana[/]"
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


@command("/calendar", options=calendar.PERIODOS)
def _agenda(ctx: Context, periodo: str) -> None:
    resultado = calendar.eventos_del_periodo(periodo)
    if resultado is None:
        ctx.console.error(f"No entiendo el periodo «{periodo}».")
        ctx.console.info(
            "Prueba con: " + ", ".join(calendar.PERIODOS) + ", o un día (lunes, 15/10)."
        )
        return
    eventos, _desde, hasta = resultado
    titulo = periodo or f"próximos {calendar.DIAS_POR_DEFECTO} días"

    if not eventos:
        ctx.console.info(f"Nada en la agenda ({titulo}).")
        siguiente = calendar.siguiente_evento_despues(hasta)
        if siguiente:
            ctx.console.info(f"Lo siguiente: {calendar.describir_evento(siguiente)}.")
        return

    tabla = _tabla("Día", "Hora", "Qué")
    tabla.title = f"[title]Agenda · {titulo}[/]"
    for evento in eventos:
        tabla.add_row(
            _dia_corto(date.fromisoformat(evento["fecha"])),
            evento["hora"] or "[muted]todo el día[/]",
            f"[text]{evento['titulo']}[/]",
        )
    ctx.console.show(tabla)


# ---------------------------------------------------------------- /reminders


@command("/reminders")
def _recordatorios(ctx: Context, _argumento: str) -> None:
    lista = reminders.pendientes()
    if not lista:
        ctx.console.info("No tienes recordatorios pendientes.")
        return
    tabla = _tabla("Cuándo", "Falta", "Qué")
    tabla.title = "[title]Recordatorios[/]"
    for momento, texto in lista:
        tabla.add_row(
            f"{_dia_corto(momento.date())} {momento:%H:%M}",
            f"[warning]{_cuanto_falta(momento)}[/]",
            f"[text]{texto}[/]",
        )
    ctx.console.show(tabla)


# ---------------------------------------------------------------- /notes


def _titulos_de_notas() -> list[str]:
    """Para autocompletar /notes con los títulos de mis notas."""
    return [n["titulo"] for n in notes.todas_las_notas()]


@command("/notes", options=_titulos_de_notas)
def _notas(ctx: Context, titulo: str) -> None:
    if not titulo:
        todas = notes.todas_las_notas()
        if not todas:
            ctx.console.info("No tienes notas. Pídeselo a Echo: «apunta que...».")
            return
        tabla = _tabla("Nota", "Contenido", "Cambiada")
        tabla.title = "[title]Notas[/]"
        for nota in todas:
            lineas = nota["lineas"]
            resumen = " · ".join(lineas[:3]) + (
                f" [muted](+{len(lineas) - 3})[/]" if len(lineas) > 3 else ""
            )
            tabla.add_row(
                f"[accent]{nota['titulo']}[/]",
                f"[text]{resumen or '[muted]vacía[/]'}[/]",
                _dia_corto(date.fromisoformat(nota["modificada"])),
            )
        ctx.console.show(tabla)
        ctx.console.info(
            "Escribe /notes <nombre> para ver una entera (Tab completa el nombre)."
        )
        return

    encontradas = notes.notas_con_titulo(titulo)
    if not encontradas:
        ctx.console.error(f"No tienes ninguna nota llamada «{titulo}».")
        return
    for nota in encontradas:
        contenido = Text()
        for i, linea in enumerate(nota["lineas"]):
            if i:
                contenido.append("\n")
            contenido.append("• ", style="accent").append(linea, style="text")
        if not nota["lineas"]:
            contenido.append("(vacía)", style="muted")
        ctx.console.show(
            Panel(
                contenido,
                box=ROUNDED,
                border_style=ctx.console.colors["border"],
                title=f"[title]{nota['titulo']}[/]",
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


@command("/weather")
def _tiempo(ctx: Context, ciudad: str) -> None:
    with ctx.console.thinking("consultando el tiempo…"):
        try:
            datos = weather.pronostico(ciudad, 3)
        except OSError:  # sin internet o Open-Meteo caído
            datos = "No puedo conectar con el servicio del tiempo. ¿Hay internet?"
    if isinstance(datos, str):
        ctx.console.error(datos)
        return

    actual = datos["actual"]
    codigo = actual["weather_code"]
    ctx.console.show(
        f"\n  {_icono(codigo)}  [bold text]{datos['lugar']}[/] [muted]ahora:[/] "
        f"[text]{weather.describir(codigo)}, [bold accent2]{round(actual['temperature_2m'])}°[/][/] "
        f"[muted](sensación {round(actual['apparent_temperature'])}°, "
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
            f"[text]{weather.describir(diario['weather_code'][i])}[/]",
            f"[accent]{round(diario['temperature_2m_min'][i])}°[/]",
            f"[accent2]{round(diario['temperature_2m_max'][i])}°[/]",
            f"[{color_lluvia}]{lluvia} %[/]",
        )
    ctx.console.show(tabla)


# ---------------------------------------------------------------- /calc y /convert


@command("/calc")
def _calc(ctx: Context, expresion: str) -> None:
    if not expresion:
        ctx.console.info("Escribe la cuenta detrás: /calc (1200 - 350) * 1,21")
        return
    resultado = calculator.calcular_texto(expresion)
    if " = " not in resultado:  # no se ha podido calcular: es un mensaje de error
        ctx.console.error(resultado)
        return
    cuenta, valor = resultado.rsplit(" = ", 1)
    ctx.console.show(f"  [text]{cuenta}[/] [muted]=[/] [bold accent2]{valor}[/]")


# "3 millas a km", "100 F en C", "50 usd to eur"
_CONVERSION = re.compile(
    r"^\s*([\d.,]+)\s*(.+?)\s+(?:a|en|to)\s+(.+?)\s*$", re.IGNORECASE
)


@command("/convert")
def _convert(ctx: Context, texto: str) -> None:
    partes = _CONVERSION.match(texto)
    if not partes:
        ctx.console.info(
            "Así: /convert 3 millas a km · /convert 100 F a C · /convert 50 dólares a euros"
        )
        return
    cantidad, de, a = partes.groups()
    with ctx.console.thinking("convirtiendo…"):  # las monedas tardan un poco (internet)
        resultado = conversions.convertir(cantidad, de, a)
    if " = " not in resultado:
        ctx.console.error(resultado)
        return
    origen, destino = resultado.split(" = ", 1)
    destino, _, nota = destino.partition(" (")
    ctx.console.show(f"  [text]{origen}[/] [muted]=[/] [bold accent2]{destino}[/]")
    if nota:
        ctx.console.info(f"  ({nota}")


# ---------------------------------------------------------------- /copy


@command("/copy")
def _copy(ctx: Context, _argumento: str) -> None:
    # La última respuesta con texto (los turnos con herramientas guardan
    # también mensajes vacíos del modelo pidiendo la herramienta).
    ultima = next(
        (
            m["content"]
            for m in reversed(ctx.brain.historial)
            if m["role"] == "assistant" and (m["content"] or "").strip()
        ),
        None,
    )
    if ultima is None:
        ctx.console.info("Todavía no hay ninguna respuesta que copiar.")
        return
    try:
        clipboard.copiar(ultima.strip())
    except clipboard.ErrorPortapapeles as error:
        ctx.console.error(f"No he podido copiar: {error}.")
        return
    ctx.console.success(
        f"Copiada la última respuesta ({len(ultima.strip())} caracteres). Pégala con Ctrl+V."
    )


# ---------------------------------------------------------------- /morning


def _linea_tiempo() -> str:
    """'🌞 Madrid: despejado, 19° ahora · hoy 6°–18° · lluvia 10 %'."""
    try:
        datos = weather.pronostico("", 3)
    except OSError:  # sin internet: el resto del resumen sale igual
        return "[muted]No puedo consultar el tiempo ahora (¿hay internet?).[/]"
    if isinstance(datos, str):
        return f"[muted]{datos}[/]"
    actual, diario = datos["actual"], datos["diario"]
    lluvia = diario["precipitation_probability_max"][0] or 0
    color_lluvia = "aviso" if lluvia >= 50 else "tenue"
    return (
        f"{_icono(actual['weather_code'])}  [bold text]{datos['lugar']}[/]: "
        f"[text]{weather.describir(actual['weather_code'])}, "
        f"[bold accent2]{round(actual['temperature_2m'])}°[/] ahora[/] [muted]·[/] "
        f"[text]hoy [accent]{round(diario['temperature_2m_min'][0])}°[/]–"
        f"[accent2]{round(diario['temperature_2m_max'][0])}°[/][/] [muted]·[/] "
        f"[{color_lluvia}]lluvia {lluvia} %[/]"
    )


def _lineas_agenda(periodo: str) -> list[str]:
    """Los eventos de 'hoy' o 'mañana', una línea cada uno."""
    eventos, _desde, _hasta = calendar.eventos_del_periodo(periodo)
    return [
        # Ancho fijo, para que "todo el día" no descuadre las horas.
        f"  [accent]{(e['hora'] or 'todo el día'):<11}[/]  [text]{e['titulo']}[/]"
        for e in eventos
    ]


def resumen_del_dia(nombre: str = "") -> tuple[str, str]:
    """(título, texto) de /morning: tiempo, agenda y recordatorios de hoy, y mañana."""
    hoy = ahora()
    partes = [_linea_tiempo(), ""]

    partes.append("[title]Hoy en la agenda[/]")
    agenda_hoy = _lineas_agenda("hoy")
    if agenda_hoy:
        partes += agenda_hoy
    else:
        partes.append("  [muted]Nada apuntado.[/]")
        siguiente = calendar.siguiente_evento_despues(hoy.date())
        if siguiente:
            partes.append(
                f"  [muted]Lo siguiente: {calendar.describir_evento(siguiente)}.[/]"
            )

    partes += ["", "[title]Recordatorios de hoy[/]"]
    de_hoy = [(m, t) for m, t in reminders.pendientes() if m.date() == hoy.date()]
    if de_hoy:
        partes += [
            f"  [accent]{m:%H:%M}{'':<6}[/]  [text]{t}[/] [warning]({_cuanto_falta(m)})[/]"
            for m, t in de_hoy
        ]
    else:
        partes.append("  [muted]Ninguno.[/]")

    manana = _lineas_agenda("mañana")
    if manana:
        partes += ["", "[title]Mañana[/]", *manana]

    saludo = f"Buenos días, {nombre}" if nombre and hoy.hour < 14 else "Tu día"
    fecha = f"{DIAS[hoy.weekday()]} {hoy.day} de {MESES[hoy.month - 1]}"
    return f"☀ {saludo} · {fecha}", "\n".join(partes)


# Qué día se enseñó el resumen por última vez (para no repetirlo al abrir Echo).
ULTIMO_RESUMEN = DATA / "last_morning.txt"


def toca_resumen(config: dict) -> bool:
    """¿Hay que enseñar /morning al abrir Echo? Por la mañana, una vez al día."""
    ajustes = config.get("morning", {})
    if not ajustes.get("on_open", True) or ahora().hour >= ajustes.get("until", 13):
        return False
    try:
        return (
            ULTIMO_RESUMEN.read_text(encoding="utf-8").strip()
            != ahora().date().isoformat()
        )
    except OSError:
        return True  # nunca se ha enseñado


@command("/morning")
def _morning(ctx: Context, _argumento: str) -> None:
    # Si lo pido a mano por la mañana, tampoco sale solo al volver a abrir Echo.
    with suppress(OSError):
        ULTIMO_RESUMEN.parent.mkdir(exist_ok=True)
        ULTIMO_RESUMEN.write_text(ahora().date().isoformat(), encoding="utf-8")
    nombre = ctx.config.get("user", {}).get("name", "")
    with ctx.console.thinking("preparando tu día…"):
        titulo, texto = resumen_del_dia(nombre)
    ctx.console.show(
        Panel(
            texto,
            box=ROUNDED,
            border_style=ctx.console.colors["border"],
            title=f"[title]{titulo}[/]",
            title_align="left",
            padding=(1, 2),
        )
    )
