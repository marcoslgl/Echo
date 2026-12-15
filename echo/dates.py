"""Utilidades de fechas que comparten varias herramientas (recordatorios, agenda...).

Regla de oro: las fechas las calcula el código, no el modelo. Los modelos
pequeños se equivocan a menudo contando días ("el lunes" -> sábado 10).
"""

import re
from datetime import date, datetime, time, timedelta

# Nombres en español escritos a mano, para no depender del idioma de Windows.
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]


def ahora() -> datetime:
    """La hora actual, con la zona horaria del ordenador (tiene en cuenta el
    cambio de hora de verano)."""
    return datetime.now().astimezone()


def hoy() -> date:
    return ahora().date()


def numero(valor) -> int:
    """El modelo a veces manda los números como texto ("15"): los convertimos."""
    try:
        return max(0, int(float(valor or 0)))
    except (TypeError, ValueError):
        return 0


def sin_tildes(texto: str) -> str:
    """Quita las tildes (la ñ se queda: "mañana" sigue siendo "mañana")."""
    return texto.translate(str.maketrans("áéíóú", "aeiou"))


def leer_hora(texto: str) -> time | None:
    """'09:30' o '9:30' -> time(9, 30). None si no es una hora válida."""
    try:
        horas, minutos = (texto or "").strip().split(":")
        return time(int(horas), int(minutos))
    except ValueError:
        return None


def calcular_dia(dia: str, hora_del_dia: time | None = None) -> date | None:
    """Convierte 'hoy', 'mañana', 'pasado mañana', 'lunes'... o una fecha
    ('2026-10-15', '15/10', '15/10/2026', 'viernes 16', '16 de octubre',
    'el 16') en un día concreto. None si no se entiende.

    Con un día de la semana se elige el próximo con ese nombre. Si es hoy y
    la hora ya ha pasado, el de la semana que viene.
    """
    dia = sin_tildes((dia or "hoy").strip().lower()).removeprefix("el ")
    # "próximo martes" y "martes que viene" = el próximo martes
    dia = dia.removeprefix("proximo ").removesuffix(" que viene")
    dia_de_hoy = hoy()
    if dia in ("", "hoy"):
        return dia_de_hoy
    if dia == "mañana":
        return dia_de_hoy + timedelta(days=1)
    if dia == "pasado mañana":
        return dia_de_hoy + timedelta(days=2)
    dias_semana = [sin_tildes(d) for d in DIAS]
    if dia in dias_semana:
        faltan = (dias_semana.index(dia) - dia_de_hoy.weekday()) % 7
        if faltan == 0 and hora_del_dia is not None and hora_del_dia <= ahora().time():
            faltan = 7
        return dia_de_hoy + timedelta(days=faltan)
    hablada = _fecha_hablada(dia, dias_semana, dia_de_hoy)
    if hablada is not None:
        return hablada
    try:
        if "-" in dia:  # 2026-10-15
            return date.fromisoformat(dia)
        partes = [int(p) for p in dia.split("/")]  # 15/10 o 15/10/2026
        if len(partes) == 3:
            return date(partes[2], partes[1], partes[0])
        if len(partes) == 2:  # sin año: este año, o el que viene si ya pasó
            fecha = date(dia_de_hoy.year, partes[1], partes[0])
            return (
                fecha
                if fecha >= dia_de_hoy
                else fecha.replace(year=dia_de_hoy.year + 1)
            )
    except ValueError:
        pass
    return None


def _fecha_hablada(dia: str, dias_semana: list[str], dia_de_hoy: date) -> date | None:
    """Fechas como las decimos: 'viernes 16', 'el 16', 'día 16', '16 de octubre',
    'viernes 16 de octubre de 2026'. El nombre del día se ignora: manda el número.
    Sin mes, el próximo día 16 (este mes, o el que viene si ya pasó); sin año,
    este año (o el que viene si ya pasó)."""
    patron = (
        rf"(?:(?:{'|'.join(dias_semana)}),? )?(?:dia )?(\d{{1,2}})"
        rf"(?: de ({'|'.join(MESES)}))?(?:,? de (\d{{4}}))?"
    )
    encontrado = re.fullmatch(patron, dia)
    if not encontrado:
        return None
    numero_dia, mes, anio = encontrado.groups()
    try:
        if mes is None:  # "el 16": este mes o el siguiente
            fecha = dia_de_hoy.replace(day=int(numero_dia))
            if fecha < dia_de_hoy:
                siguiente = dia_de_hoy.replace(day=1) + timedelta(days=32)
                fecha = siguiente.replace(day=int(numero_dia))
            return fecha
        fecha = date(
            int(anio or dia_de_hoy.year), MESES.index(mes) + 1, int(numero_dia)
        )
        if anio is None and fecha < dia_de_hoy:
            fecha = fecha.replace(year=dia_de_hoy.year + 1)
        return fecha
    except ValueError:  # 31 de febrero...
        return None


def completar_dia(dia: str, mensaje: str) -> str:
    """Si el modelo manda solo 'viernes' pero yo escribí 'el viernes 16',
    devuelve 'viernes 16'.

    El modelo a veces se come el número al pasar el día a la herramienta, y
    "viernes" a secas es el próximo viernes (el 9 en vez del 16). Mi mensaje
    es la fuente fiable: si en él va ese día de la semana con un número
    detrás, se usa eso.
    """
    limpio = sin_tildes((dia or "").strip().lower()).removeprefix("el ")
    if limpio not in [sin_tildes(d) for d in DIAS]:
        return dia  # ya trae número, o es "mañana", "15/10"...
    meses = "|".join(MESES)
    encontrado = re.search(
        rf"\b{limpio},? (\d{{1,2}}(?: de (?:{meses}))?(?:,? de \d{{4}})?)\b",
        sin_tildes((mensaje or "").lower()),
    )
    return f"{limpio} {encontrado.group(1)}" if encontrado else dia


def separar_fecha(texto: str) -> tuple[date | None, str]:
    """Busca una fecha dentro de un texto: 'citas del 16 de octubre' ->
    (16 de octubre, 'citas del'). Si no hay ninguna, (None, texto)."""
    limpio = sin_tildes((texto or "").lower())
    dias = "|".join(sin_tildes(d) for d in DIAS)
    patron = (  # las formas con "/" y "-" primero: si no, en "16/10" cogería solo "16"
        r"\b\d{1,2}/\d{1,2}(?:/\d{4})?\b|\b\d{4}-\d{2}-\d{2}\b"
        rf"|\b(?:(?:{dias}),? )?(?:dia )?\d{{1,2}}(?: de (?:{'|'.join(MESES)}))?(?:,? de \d{{4}})?\b"
        rf"|\bpasado mañana\b|\bmañana\b|\bhoy\b|\b(?:{dias})\b"
    )
    for encontrado in re.finditer(patron, limpio):
        fecha = calcular_dia(encontrado.group())
        if fecha is not None:
            resto = (limpio[: encontrado.start()] + limpio[encontrado.end() :]).strip()
            return fecha, resto
    return None, texto


def nombre_dia(fecha: date) -> str:
    """'hoy' / 'mañana' / 'el jueves 15 de octubre' (con el año si no es este)."""
    dia_de_hoy = hoy()
    if fecha == dia_de_hoy:
        return "hoy"
    if fecha == dia_de_hoy + timedelta(days=1):
        return "mañana"
    texto = f"el {DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]}"
    if fecha.year != dia_de_hoy.year:
        texto += f" de {fecha.year}"
    return texto


def describir_momento(momento: datetime) -> str:
    """'hoy a las 18:30' / 'mañana a las 10:00' / 'el lunes 5 de octubre a las 09:00'."""
    return f"{nombre_dia(momento.date())} a las {momento:%H:%M}"
