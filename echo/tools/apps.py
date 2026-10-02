"""Herramientas para abrir programas y páginas web.

Por seguridad, solo se abren programas de la lista blanca: la lista
"aplicaciones" de la configuración y los accesos directos del escritorio.
Las webs solo si empiezan por http:// o https://. Así el modelo nunca puede
ejecutar algo que se haya inventado.
"""

import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

from echo.config import cargar_config
from echo.tools import herramienta

_CONFIG = cargar_config()


def _accesos_del_escritorio() -> dict[str, str]:
    """Busca los accesos directos (.lnk y .url) de mi escritorio y del público.

    Devuelve nombre en minúsculas -> ruta del acceso directo.
    Abrir un acceso directo es lo mismo que hacerle doble clic.
    """
    escritorios = [
        Path.home() / "Desktop",
        Path.home() / "OneDrive" / "Desktop",  # si OneDrive sincroniza el escritorio
        Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
    ]
    accesos = {}
    for carpeta in escritorios:
        if not carpeta.is_dir():
            continue
        for archivo in carpeta.iterdir():
            # Se salta el acceso directo del propio Echo, para que no se abra a sí mismo.
            if (
                archivo.suffix.lower() in (".lnk", ".url")
                and archivo.stem.lower() != "echo"
            ):
                accesos[archivo.stem.lower()] = str(archivo)
    return accesos


# Lista blanca: nombre en minúsculas -> lo que se abre.
# Primero el escritorio y después la configuración, para que si un nombre
# está en los dos sitios gane lo que yo he puesto en la configuración.
APLICACIONES = {}
if _CONFIG.get("abrir_escritorio") and sys.platform == "win32":
    APLICACIONES.update(_accesos_del_escritorio())
APLICACIONES.update(
    {
        nombre.lower(): destino
        for nombre, destino in _CONFIG.get("aplicaciones", {}).items()
    }
)

# Navegador elegido para las webs. Si está en la lista blanca usamos su destino
# ("chrome" -> chrome); si no, el nombre tal cual. Vacío = predeterminado del sistema.
_navegador = (_CONFIG.get("navegador") or "").strip()
NAVEGADOR = APLICACIONES.get(_navegador.lower(), _navegador)


def _abrir(destino: str) -> None:
    """Abre un programa o protocolo con el sistema operativo.

    Seguro porque 'destino' siempre sale de la lista blanca, nunca del modelo.
    """
    if sys.platform == "win32":
        os.startfile(destino)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-a", destino])
    else:
        subprocess.Popen([destino])


@herramienta
def abrir_programa(nombre: str) -> str:
    """Abre un programa del ordenador. Solo puede abrir los de la lista de programas disponibles.

    Args:
        nombre: Nombre del programa tal y como aparece en la lista de disponibles.
    """
    destino = APLICACIONES.get(nombre.strip().lower())
    if destino is None:
        disponibles = ", ".join(APLICACIONES)
        return (
            f"No tengo '{nombre}' en la lista de programas. Puedo abrir: {disponibles}."
        )
    _abrir(destino)
    return f"He abierto {nombre}."


# El modelo solo ve el docstring, así que le añadimos la lista de programas
# disponibles para que sepa qué nombres puede usar.
abrir_programa.__doc__ = abrir_programa.__doc__.replace(
    "Solo puede abrir los de la lista de programas disponibles.",
    f"Programas disponibles: {', '.join(APLICACIONES)}.",
)


@herramienta
def abrir_web(direccion: str) -> str:
    """Abre una página web en el navegador.

    Args:
        direccion: Dirección de la web, por ejemplo youtube.com o https://www.wikipedia.org
    """
    direccion = direccion.strip()
    rechazo = (
        f"No puedo abrir '{direccion}': solo abro páginas web normales (http o https)."
    )

    # Una URL válida no lleva espacios ni comillas. Si las lleva, podría colar
    # opciones extra al navegador, así que la rechazamos.
    if any(c.isspace() or c in "\"'<>" for c in direccion):
        return rechazo

    # Si ya trae un esquema ("algo:"), tiene que ser http o https.
    # Así se rechazan cosas como file:, javascript: o ms-settings:.
    esquema = urlparse(direccion).scheme.lower()
    if esquema and esquema not in ("http", "https") and "." not in esquema:
        return rechazo
    if not esquema or "." in esquema:
        # "youtube.com" no trae esquema: le ponemos https://
        direccion = "https://" + direccion

    # Comprobación final: esquema web y un dominio con punto (youtube.com).
    partes = urlparse(direccion)
    if partes.scheme not in ("http", "https") or "." not in (partes.hostname or ""):
        return rechazo

    if NAVEGADOR and sys.platform == "win32":
        # Abrimos el navegador elegido pasándole la dirección entre comillas.
        os.startfile(NAVEGADOR, arguments=f'"{direccion}"')
    else:
        webbrowser.open(direccion)
    return f"He abierto {direccion} en el navegador."
