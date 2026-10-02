"""Herramienta para cerrar programas.

Primero intenta cerrarlo por las buenas (como pulsar la X), sin preguntar:
si hay algo sin guardar, el propio programa lo pregunta. Si no se cierra,
me pregunta si lo fuerza; forzar nunca ocurre sin un sí mío.

Solo cierra programas de la misma lista blanca que se pueden abrir.
El problema es saber qué proceso (.exe) corresponde a cada nombre: por ejemplo
"visual studio code" es Code.exe y "calculadora" es CalculatorApp.exe. Para
averiguarlo juntamos varias pistas (ver _procesos_candidatos).
"""

import os
import re
import subprocess
import sys
from functools import cache
from pathlib import Path

import psutil

from echo.tools import herramienta, preguntar_al_usuario
from echo.tools.apps import APLICACIONES

# Procesos que nunca se cierran: el Explorador (se iría la barra de tareas),
# el propio Echo, Ollama, las terminales y procesos del sistema.
PROTEGIDOS = {
    "explorer",
    "python",
    "pythonw",
    "ollama",
    "ollamaapp",
    "cmd",
    "powershell",
    "windowsterminal",
    "conhost",
    "svchost",
    "system",
}

# Programas de Windows cuyo proceso no se llama igual que su comando.
PROCESOS_CONOCIDOS = {
    "calc": "calculatorapp",
    "ms-settings:": "systemsettings",
}

# Segundos que esperamos a que un programa se cierre por las buenas.
ESPERA_CIERRE = 4


def _normalizar(texto: str) -> str:
    """'GitHub Desktop.exe' -> 'githubdesktopexe'. Así se comparan nombres sin
    importar mayúsculas, espacios ni puntos."""
    return re.sub(r"[^a-z0-9]", "", texto.lower())


@cache
def _destinos_de_accesos() -> dict[str, str]:
    """Averigua a qué .exe apunta cada acceso directo (.lnk) de la lista blanca.

    Python no sabe leer .lnk por sí solo, así que se lo preguntamos a Windows
    con una sola llamada a PowerShell. Con @cache solo se hace la primera vez.
    Devuelve ruta del acceso directo -> nombre del .exe (sin extensión).
    """
    accesos = [d for d in APLICACIONES.values() if d.lower().endswith(".lnk")]
    if sys.platform != "win32" or not accesos:
        return {}
    # Las comillas simples se escapan duplicándolas dentro de PowerShell.
    lista = ",".join("'" + ruta.replace("'", "''") + "'" for ruta in accesos)
    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"foreach ($r in @({lista})) {{ $r + '|' + $ws.CreateShortcut($r).TargetPath }}"
    )
    salida = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    ).stdout
    destinos = {}
    for linea in salida.splitlines():
        ruta, _, destino = linea.partition("|")
        if destino:
            destinos[ruta] = Path(destino).stem
    return destinos


def _procesos_candidatos(nombre: str) -> set[str]:
    """Nombres de proceso (normalizados) que pueden corresponder a un programa."""
    destino = APLICACIONES[nombre]
    candidatos = {_normalizar(nombre)}  # "discord" -> Discord.exe

    if destino.lower().endswith(".lnk"):
        # Acceso directo: el .exe al que apunta ("Visual Studio Code" -> Code.exe)
        exe = _destinos_de_accesos().get(destino)
        if exe:
            candidatos.add(_normalizar(exe))
    elif not destino.lower().endswith(".url"):
        # Comando o protocolo: "chrome" -> chrome.exe, "steam://open/main" -> steam.exe
        conocido = PROCESOS_CONOCIDOS.get(destino.lower())
        base = conocido or destino.split(":")[0]
        candidatos.add(_normalizar(base))

    return candidatos - PROTEGIDOS


def _buscar_procesos(nombre: str) -> list[psutil.Process]:
    """Procesos abiertos ahora mismo que corresponden al programa."""
    candidatos = _procesos_candidatos(nombre)
    propios = {os.getpid(), os.getppid()}  # nunca el propio Echo
    encontrados = []
    for proceso in psutil.process_iter(["name"]):
        nombre_proceso = _normalizar(Path(proceso.info["name"] or "").stem)
        if nombre_proceso in candidatos and proceso.pid not in propios:
            encontrados.append(proceso)
    return encontrados


def _taskkill(procesos: list[psutil.Process], forzar: bool) -> list[psutil.Process]:
    """Pide a Windows que cierre los procesos y devuelve los que siguen abiertos.

    Sin /F es como pulsar la X: el programa puede preguntar si guardar.
    Con /F se cierra en seco y se pierde lo que no esté guardado.
    """
    for exe in {p.info["name"] for p in procesos}:
        orden = ["taskkill", "/IM", exe, "/T"] + (["/F"] if forzar else [])
        subprocess.run(orden, capture_output=True, check=False)
    # Esperamos un poco y miramos si de verdad se ha cerrado.
    _, siguen = psutil.wait_procs(procesos, timeout=ESPERA_CIERRE)
    return siguen


@herramienta
def cerrar_programa(nombre: str) -> str:
    """Cierra un programa abierto. Solo puede cerrar los de la lista de programas disponibles. Si no se cierra, la herramienta ya pregunta al usuario si forzarlo.

    Args:
        nombre: Nombre del programa tal y como aparece en la lista de disponibles.
    """
    clave = nombre.strip().lower()
    if clave not in APLICACIONES or clave == "explorador de archivos":
        return f"No tengo '{nombre}' en la lista de programas que puedo cerrar."

    procesos = _buscar_procesos(clave)
    if not procesos:
        return f"{nombre} no está abierto (o no he encontrado su proceso)."

    # 1º por las buenas, sin preguntar.
    siguen = _taskkill(procesos, forzar=False)
    if not siguen:
        return f"He cerrado {nombre}."

    # No se ha cerrado (está preguntando si guardar o se ha escondido junto
    # al reloj). Forzar solo si yo digo que sí.
    if not preguntar_al_usuario(
        f"{nombre} no se ha cerrado. ¿Lo cierro a la fuerza? "
        "Se perderá lo que no esté guardado"
    ):
        return (
            f"{nombre} sigue abierto y el usuario no quiere forzarlo. "
            "Puede que esté preguntando si guardar algo. No lo intentes otra vez."
        )
    if _taskkill(siguen, forzar=True):
        return f"Ni a la fuerza he podido cerrar {nombre}."
    return f"He cerrado {nombre} a la fuerza."


# Igual que en abrir_programa: el modelo necesita ver la lista de nombres.
cerrar_programa.__doc__ = cerrar_programa.__doc__.replace(
    "Solo puede cerrar los de la lista de programas disponibles.",
    "Programas disponibles: "
    + ", ".join(n for n in APLICACIONES if n != "explorador de archivos")
    + ".",
)
