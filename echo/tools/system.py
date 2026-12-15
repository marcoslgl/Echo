"""Herramientas del sistema: hora, fecha y estado del ordenador."""

from datetime import datetime

import psutil

from echo import language
from echo.dates import DIAS, MESES
from echo.tools import herramienta

# Los mismos nombres en inglés (escritos a mano: no dependen del idioma de Windows).
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]  # fmt: skip


def fecha_de_hoy() -> str:
    """Texto con la fecha de hoy en el idioma de Echo, p. ej. "Hoy es viernes,
    2 de octubre de 2026" o "Today is Friday, 2 October 2026" (día/mes, como en
    España y en Reino Unido).

    No es una herramienta: la usan obtener_fecha_hora y el system prompt del cerebro.
    """
    hoy = datetime.now().astimezone()  # hora local, con zona horaria
    if language.current() == "en":
        return f"Today is {DAYS[hoy.weekday()]}, {hoy.day} {MONTHS[hoy.month - 1]} {hoy.year}"
    return f"Hoy es {DIAS[hoy.weekday()]}, {hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"


@herramienta
def obtener_fecha_hora() -> str:
    """Devuelve la fecha y la hora actuales. Úsala siempre que pregunten qué hora es, qué día es hoy o la fecha."""
    ahora = datetime.now().astimezone()
    return f"{fecha_de_hoy()}. Son las {ahora:%H:%M}."


@herramienta
def estado_ordenador() -> str:
    """Devuelve el uso de CPU, de memoria RAM y la batería del ordenador. Úsala cuando pregunten cómo va el ordenador, si va cargado o cuánta batería queda."""
    # Medimos la CPU durante medio segundo para tener un valor fiable.
    cpu = psutil.cpu_percent(interval=0.5)

    ram = psutil.virtual_memory()
    gb = 1024**3
    texto = (
        f"CPU al {cpu:.0f} %. "
        f"Memoria RAM: {ram.used / gb:.1f} GB usados de {ram.total / gb:.1f} GB ({ram.percent:.0f} %). "
    )

    bateria = psutil.sensors_battery()
    if bateria is None:
        texto += "Este ordenador no tiene batería."
    else:
        enchufado = "enchufado" if bateria.power_plugged else "sin enchufar"
        texto += f"Batería al {bateria.percent:.0f} %, {enchufado}."
    return texto
