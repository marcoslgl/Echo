"""Conexión con Google Calendar (opcional): la agenda de Echo se sincroniza
con mi calendario de Google en los dos sentidos.

Cómo: un pequeño programa de Google Apps Script (extras/google_calendar.gs)
vive en mi cuenta de Google y trabaja en mi calendario. Echo le manda
peticiones a su dirección web con una clave secreta. Así no hace falta un
proyecto de Google Cloud ni un permiso que caduque: se da una vez al instalar
el script.

- Solo se usa si en la config está google_calendar.activado: true y en .env
  están GOOGLE_SCRIPT_URL y GOOGLE_SCRIPT_CLAVE (el .env no se sube).
- Probar la conexión:  .venv\\Scripts\\python.exe -m echo.google_calendar
- Sin librerías: las peticiones van con urllib, que viene con Python.
"""

import json
import os
import urllib.request
from datetime import date, datetime, time, timedelta

from dotenv import load_dotenv

from echo.config import RAIZ, cargar_config
from echo.fechas import hoy as dia_de_hoy

load_dotenv(RAIZ / ".env")  # mete las variables de .env en os.environ

_CONFIG = cargar_config().get("google_calendar", {})
CALENDARIO = _CONFIG.get("calendario") or "primary"
URL = os.environ.get("GOOGLE_SCRIPT_URL", "").strip()
CLAVE = os.environ.get("GOOGLE_SCRIPT_CLAVE", "").strip()
ESPERA = 15  # segundos como mucho por petición: sin internet, que no se cuelgue
DURACION_MINUTOS = (
    60  # un evento con hora dura esto en Google (Echo no guarda el final)
)


class SinConexion(Exception):
    """No se ha podido hablar con Google (sin internet, clave mal puesta...)."""


def activo() -> bool:
    """¿Está conectada la agenda con Google?"""
    return bool(_CONFIG.get("activado")) and bool(URL) and bool(CLAVE)


def _pedir(accion: str, **datos) -> dict:
    """Manda una petición al script y devuelve su respuesta. SinConexion si falla.

    Google contesta a la petición con una redirección a otra dirección, donde
    está la respuesta: urllib la sigue solo.
    """
    cuerpo = json.dumps(
        {"clave": CLAVE, "accion": accion, "calendario": CALENDARIO, **datos}
    ).encode("utf-8")
    peticion = urllib.request.Request(
        URL,
        data=cuerpo,
        headers={"Content-Type": "application/json", "User-Agent": "Echo"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=ESPERA) as respuesta:
            texto = respuesta.read().decode("utf-8")
    except Exception as error:
        raise SinConexion(f"No puedo hablar con Google: {error}") from error
    try:
        resultado = json.loads(texto)
    except ValueError as error:
        # Suele ser una página de Google (script mal publicado o sin permiso).
        raise SinConexion(
            "El script de Google no ha respondido bien: revisa que esté "
            "implementado como aplicación web con acceso para 'Cualquier usuario'."
        ) from error
    if "error" in resultado:
        raise SinConexion(f"Google Calendar: {resultado['error']}")
    return resultado


# ---------------------------------------------------------------- de Google a Echo


def _a_evento(item: dict) -> dict:
    """Un evento de Google en el formato de la agenda de Echo."""
    inicio = item.get("start", {})
    if "dateTime" in inicio:  # con hora: se pasa a la hora de este ordenador
        momento = datetime.fromisoformat(inicio["dateTime"]).astimezone()
        fecha, hora = momento.date().isoformat(), f"{momento:%H:%M}"
    else:  # de día completo
        fecha, hora = inicio.get("date", ""), ""
    return {
        "titulo": (item.get("summary") or "(sin título)").strip(),
        "fecha": fecha,
        "hora": hora,
        "google_id": item["id"],
    }


def descargar(desde: date, hasta: date) -> list[dict]:
    """Eventos de Google entre dos fechas (incluidas), en formato de Echo.

    Los eventos que se repiten (cada lunes...) llegan como días sueltos.
    """
    inicio = datetime.combine(desde, time.min).astimezone()
    final = datetime.combine(hasta + timedelta(days=1), time.min).astimezone()
    items = _pedir("listar", desde=inicio.isoformat(), hasta=final.isoformat())
    return [_a_evento(i) for i in items.get("items", []) if i.get("start")]


# ---------------------------------------------------------------- de Echo a Google


def crear(titulo: str, fecha: str, hora: str) -> str:
    """Crea el evento en Google y devuelve su identificador."""
    dia = date.fromisoformat(fecha)
    if hora:
        empieza = datetime.combine(dia, time.fromisoformat(hora)).astimezone()
        termina = empieza + timedelta(minutes=DURACION_MINUTOS)
        cuando = {
            "start": {"dateTime": empieza.isoformat()},
            "end": {"dateTime": termina.isoformat()},
        }
    else:  # día completo: en Google el final es el día siguiente (no incluido)
        cuando = {
            "start": {"date": dia.isoformat()},
            "end": {"date": (dia + timedelta(days=1)).isoformat()},
        }
    return _pedir("crear", evento={"summary": titulo, **cuando})["id"]


def borrar(google_id: str) -> None:
    """Borra el evento de Google (si ya no estaba allí, el script no da error)."""
    _pedir("borrar", id=google_id)


# ---------------------------------------------------------------- probar


def probar() -> None:
    """Comprueba la conexión contando los eventos de los próximos 30 días."""
    if not (URL and CLAVE):
        print(
            "Faltan GOOGLE_SCRIPT_URL y GOOGLE_SCRIPT_CLAVE en .env (mira el README)."
        )
        return
    hoy = dia_de_hoy()
    try:
        eventos = descargar(hoy, hoy + timedelta(days=30))
    except SinConexion as error:
        print(f"No funciona: {error}")
        return
    print(f"Todo bien: {len(eventos)} eventos en los próximos 30 días.")
    if not _CONFIG.get("activado"):
        print(
            "Falta activarlo: pon 'google_calendar: activado: true' en config.local.yaml"
        )


if __name__ == "__main__":
    probar()
