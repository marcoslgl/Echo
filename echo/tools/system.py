"""Herramientas del sistema: hora, fecha y estado del ordenador."""

from datetime import datetime

from echo.tools import herramienta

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


@herramienta
def obtener_fecha_hora() -> str:
    """Devuelve la fecha y la hora actuales. Úsala siempre que pregunten qué hora es, qué día es hoy o la fecha."""
    ahora = datetime.now().astimezone()  # hora local, con zona horaria
    dia_semana = DIAS[ahora.weekday()]
    mes = MESES[ahora.month - 1]
    return (
        f"Hoy es {dia_semana}, {ahora.day} de {mes} de {ahora.year}. "
        f"Son las {ahora:%H:%M}."
    )
