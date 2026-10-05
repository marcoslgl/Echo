"""Herramienta del tiempo con Open-Meteo (gratis y sin API key).

Hace dos peticiones a internet:
1. Geocodificación: convierte el nombre de la ciudad en coordenadas.
2. Pronóstico: el tiempo actual y el de los próximos días en esas coordenadas.
Solo se envía el nombre de la ciudad; nada más sobre mí.
"""

import json
import urllib.parse
import urllib.request
from datetime import date
from functools import cache

from echo.config import cargar_config
from echo.fechas import DIAS, MESES
from echo.tools import herramienta

URL_GEOCODIFICAR = "https://geocoding-api.open-meteo.com/v1/search"
URL_PRONOSTICO = "https://api.open-meteo.com/v1/forecast"

# Ciudad por defecto: la de config.local.yaml.
CIUDAD_POR_DEFECTO = (cargar_config().get("ubicacion", {}).get("ciudad") or "").strip()

# Códigos del tiempo de la OMM que usa Open-Meteo, traducidos a texto.
# https://open-meteo.com/en/docs (sección "WMO Weather interpretation codes")
DESCRIPCIONES = {
    0: "despejado",
    1: "casi despejado",
    2: "parcialmente nublado",
    3: "nublado",
    45: "niebla",
    48: "niebla con escarcha",
    51: "llovizna débil",
    53: "llovizna",
    55: "llovizna intensa",
    56: "llovizna helada",
    57: "llovizna helada intensa",
    61: "lluvia débil",
    63: "lluvia",
    65: "lluvia fuerte",
    66: "lluvia helada",
    67: "lluvia helada fuerte",
    71: "nevada débil",
    73: "nieve",
    75: "nevada fuerte",
    77: "granizo fino",
    80: "chubascos débiles",
    81: "chubascos",
    82: "chubascos fuertes",
    85: "chubascos de nieve",
    86: "chubascos de nieve fuertes",
    95: "tormenta",
    96: "tormenta con granizo",
    99: "tormenta fuerte con granizo",
}


def _pedir_json(url: str, **parametros) -> dict:
    """Hace una petición GET y devuelve la respuesta JSON como diccionario."""
    direccion = url + "?" + urllib.parse.urlencode(parametros)
    with urllib.request.urlopen(direccion, timeout=10) as respuesta:
        return json.load(respuesta)


@cache  # la misma ciudad no se busca dos veces mientras Echo esté abierto
def _coordenadas(ciudad: str) -> tuple[str, float, float] | None:
    """Nombre oficial, latitud y longitud de una ciudad (o None si no existe)."""
    datos = _pedir_json(URL_GEOCODIFICAR, name=ciudad, count=1, language="es")
    resultados = datos.get("results")
    if not resultados:
        return None
    lugar = resultados[0]
    return lugar["name"], lugar["latitude"], lugar["longitude"]


def describir(codigo: int) -> str:
    return DESCRIPCIONES.get(codigo, "tiempo variable")


def nombre_del_dia(fecha_iso: str, hoy: date) -> str:
    """'2026-10-03' -> 'mañana, sábado 3 de octubre'."""
    fecha = date.fromisoformat(fecha_iso)
    texto = f"{DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]}"
    diferencia = (fecha - hoy).days
    if diferencia == 0:
        return f"hoy, {texto}"
    if diferencia == 1:
        return f"mañana, {texto}"
    return texto


def pronostico(ciudad: str = "", dias: int = 3) -> dict | str:
    """Pide el tiempo a Open-Meteo y lo devuelve sin formatear.

    Devuelve un diccionario {"lugar", "actual", "diario"} o, si algo no
    cuadra, un texto explicando el problema. La usan la herramienta (que lo
    convierte en texto para el modelo) y el comando /weather (que lo pinta).
    """
    ciudad = (ciudad or "").strip() or CIUDAD_POR_DEFECTO
    if not ciudad:
        return "No sé de qué ciudad. Pide al usuario que la diga o que la ponga en config.local.yaml."

    # El modelo a veces manda el número como texto ("2"): lo convertimos y
    # lo limitamos entre 3 y 7.
    try:
        # Mínimo 3 días: con 1 solo, el modelo llegó a contar el tiempo de hoy
        # como si fuera el de mañana.
        dias = max(3, min(int(dias), 7))
    except (TypeError, ValueError):
        dias = 3

    lugar = _coordenadas(ciudad)
    if lugar is None:
        return f"No encuentro ninguna ciudad llamada '{ciudad}'."
    nombre, latitud, longitud = lugar

    datos = _pedir_json(
        URL_PRONOSTICO,
        latitude=latitud,
        longitude=longitud,
        current="temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        daily="weather_code,temperature_2m_max,temperature_2m_min,"
        "precipitation_probability_max",
        timezone="auto",  # horas y días en la zona horaria de la ciudad
        forecast_days=dias,
    )
    return {"lugar": nombre, "actual": datos["current"], "diario": datos["daily"]}


@herramienta
def consultar_tiempo(ciudad: str = "", dias: int = 1) -> str:
    """Da el tiempo actual y el pronóstico de los próximos días. Úsala siempre que pregunten por el tiempo, la temperatura, la lluvia o si hace frío o calor. Del resultado, cuenta SOLO el momento por el que preguntan (ahora, hoy, mañana...), no todos los días.

    Args:
        ciudad: Ciudad por la que preguntan. Déjalo vacío ("") si no dicen ninguna.
        dias: Días de pronóstico (siempre se dan al menos hoy, mañana y pasado mañana): hasta 7 si preguntan por otro día de la semana.
    """
    datos = pronostico(ciudad, dias)
    if isinstance(datos, str):
        return datos  # el texto del problema

    actual = datos["actual"]
    ahora = (
        f"Tiempo en {datos['lugar']} ahora: {describir(actual['weather_code'])}, "
        f"{round(actual['temperature_2m'])} grados "
        f"(sensación de {round(actual['apparent_temperature'])}), "
        f"viento de {round(actual['wind_speed_10m'])} km/h."
    )
    lineas = [ahora]

    diario = datos["diario"]
    hoy = date.fromisoformat(diario["time"][0])
    for i, fecha in enumerate(diario["time"]):
        lluvia = diario["precipitation_probability_max"][i]
        lineas.append(
            f"{nombre_del_dia(fecha, hoy)}: {describir(diario['weather_code'][i])}, "
            f"entre {round(diario['temperature_2m_min'][i])} y "
            f"{round(diario['temperature_2m_max'][i])} grados, "
            f"{lluvia if lluvia is not None else 0} % de probabilidad de lluvia."
        )
    return "\n".join(lineas)


# El modelo solo ve el docstring: le decimos cuál es mi ciudad para que no se
# invente otra (llegó a poner "Madrid"). Se lee de la configuración al arrancar.
if CIUDAD_POR_DEFECTO:
    consultar_tiempo.__doc__ = consultar_tiempo.__doc__.replace(
        'Déjalo vacío ("") si no dicen ninguna.',
        f'Déjalo vacío ("") si no dicen ninguna: se usará la del usuario, {CIUDAD_POR_DEFECTO}.',
    )
