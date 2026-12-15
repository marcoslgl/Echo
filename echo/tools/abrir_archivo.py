"""Abrir un archivo o una carpeta con su programa de siempre (el PDF en el
lector de PDF, la carpeta en el Explorador...).

Seguridad: abrir un archivo con el programa predeterminado de Windows puede
EJECUTARLO (.py, .bat, .exe, .lnk, documentos con macros...). Por eso solo se
abren carpetas y los tipos de esta lista blanca, y solo dentro de las carpetas
que Echo puede leer (las mismas reglas que leer_archivo).
"""

import os
import subprocess
import sys
from pathlib import Path

from echo.tools import herramienta
from echo.tools.archivos import mostrar, resolver

# Lo único que se abre: documentos, imágenes, audio y vídeo. Nada que se
# ejecute ni que pueda llevar macros (.docm, .xlsm...).
EXTENSIONES_ABRIBLES = {
    # documentos
    ".pdf",
    ".docx",
    ".doc",
    ".odt",
    ".rtf",
    ".xlsx",
    ".xls",
    ".ods",
    ".csv",
    ".pptx",
    ".ppt",
    ".odp",
    ".txt",
    ".md",
    # imágenes
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".bmp",
    ".webp",
    ".svg",
    # audio y vídeo
    ".mp3",
    ".wav",
    ".ogg",
    ".m4a",
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
}


def _abrir_con_el_sistema(ruta: Path) -> None:
    """Lo mismo que hacer doble clic en el archivo o la carpeta."""
    if sys.platform == "win32":
        os.startfile(ruta)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(ruta)])
    else:
        subprocess.Popen(["xdg-open", str(ruta)])


@herramienta
def abrir_archivo(archivo: str) -> str:
    """Abre un archivo o una carpeta del usuario en su programa (PDF, Word, imagen, carpeta...) para que lo vea él. Úsala solo si pide abrirlo; para saber qué pone, usa leer_archivo.

    Args:
        archivo: ruta como "Escritorio/apuntes/tema1.pdf" o unas palabras de su nombre.
    """
    # Primero como archivo; si no, como carpeta ("abre la carpeta de Big Data").
    ruta = resolver(archivo)
    if isinstance(ruta, str):
        carpeta = resolver(archivo, carpeta_valida=True)
        if isinstance(carpeta, Path):
            ruta = carpeta
    if isinstance(ruta, str):
        return ruta  # el problema (no existe, hay varios, sin permiso...)

    if ruta.is_file() and ruta.suffix.lower() not in EXTENSIONES_ABRIBLES:
        return (
            f"No abro archivos '{ruta.suffix or 'sin extensión'}' por seguridad "
            "(podrían ejecutarse). Solo documentos, imágenes, audio, vídeo y carpetas."
        )
    try:
        _abrir_con_el_sistema(ruta)
    except OSError as error:
        return f"No he podido abrir '{mostrar(ruta)}': {error}"
    if ruta.is_dir():
        return f"Abierta la carpeta '{mostrar(ruta)}'."
    return f"Abierto '{mostrar(ruta)}'."
