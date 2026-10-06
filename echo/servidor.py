"""Abrir Ollama si está cerrado, y cerrarlo al salir si lo abrió Echo.

Echo arranca el servidor de Ollama (`ollama serve`) en segundo plano, sin
ventana. Al cerrar Echo, solo cierra el Ollama que abrió él: si ya estaba
abierto (por ejemplo, desde el icono junto al reloj), lo deja como estaba.
"""

import os
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx  # viene con la librería ollama
import psutil

from echo.config import RAIZ

# Cuánto esperar como mucho a que Ollama esté listo tras abrirlo.
ESPERA_MAXIMA = 60  # segundos

LOCALES = ("localhost", "127.0.0.1")


def abierto(host: str) -> bool:
    """¿Está Ollama abierto? Al instante: mira si algo escucha en su puerto.

    Preguntarle directamente (responde()) tarda ~4 s si está cerrado, porque
    Windows reintenta las conexiones rechazadas antes de darse por vencido.
    """
    direccion = urlparse(host)
    if direccion.hostname not in LOCALES:
        return responde(host)  # en otro ordenador: no queda otra que preguntar
    puerto = direccion.port or 11434
    return any(
        c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == puerto
        for c in psutil.net_connections("tcp")
    )


def responde(host: str) -> bool:
    """¿Está Ollama abierto y contestando en esa dirección?"""
    try:
        return httpx.get(f"{host}/api/version", timeout=2).is_success
    except httpx.HTTPError:
        return False


def _ejecutable() -> str | None:
    """Dónde está ollama.exe: en el PATH o donde lo deja su instalador."""
    encontrado = shutil.which("ollama")
    if encontrado:
        return encontrado
    instalado = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe"
    return str(instalado) if instalado.exists() else None


def abrir(host: str) -> subprocess.Popen | None:
    """Abre Ollama en segundo plano, sin esperar a que esté listo (para eso,
    esperar()). Devuelve el proceso para poder cerrarlo luego, o None si no
    se puede abrir (no está instalado o es un servidor de otro ordenador)."""
    if urlparse(host).hostname not in LOCALES:
        return None  # un Ollama de otro ordenador no lo podemos abrir
    ejecutable = _ejecutable()
    if ejecutable is None:
        return None

    # Lo que escribe Ollama va a logs/ollama.log (por si hay que mirar algo).
    registro = RAIZ / "logs" / "ollama.log"
    registro.parent.mkdir(exist_ok=True)
    with registro.open("a", encoding="utf-8") as salida:
        return subprocess.Popen(
            [ejecutable, "serve"],
            stdout=salida,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            # Sin abrir otra ventana de consola.
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )


def esperar(host: str, proceso: subprocess.Popen) -> bool:
    """Espera a que el Ollama recién abierto conteste. Al arrancar tarda unos
    15 s buscando la tarjeta gráfica. False si se cierra solo o no llega."""
    limite = time.monotonic() + ESPERA_MAXIMA
    while time.monotonic() < limite:
        if responde(host):
            return True
        if proceso.poll() is not None:
            return False  # se ha cerrado solo: no ha podido arrancar
        time.sleep(0.5)
    return False


def cerrar(proceso: subprocess.Popen | None) -> None:
    """Cierra el Ollama que abrió Echo (si no abrió ninguno, no hace nada)."""
    if proceso is None or proceso.poll() is not None:
        return
    proceso.terminate()
    try:
        proceso.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proceso.kill()
