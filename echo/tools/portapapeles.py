"""Portapapeles de Windows: leer lo que he copiado y copiar texto.

Sin librerías extra: se usa la API de Windows directamente con ctypes.
- Leer: abrir el portapapeles, pedir el texto (formato CF_UNICODETEXT) y cerrar.
- Copiar: reservar memoria global, copiar ahí el texto y dársela al
  portapapeles (a partir de ahí es suya: Windows la libera).

Echo solo mira el portapapeles cuando se lo pido; nunca lo vigila.
"""

import ctypes
import time
from ctypes import wintypes

from echo.tools import herramienta, mostrar_al_usuario, peticion_del_usuario

CF_UNICODETEXT = 13  # texto Unicode
GMEM_MOVEABLE = 0x0002
# Como mucho se le pasa al modelo este texto (unos 1700 tokens), igual que un adjunto.
MAX_CARACTERES = 6000
# En pantalla, como mucho estas líneas de lo copiado.
MAX_LINEAS = 30

try:
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
except (AttributeError, OSError):  # no es Windows
    _user32 = _kernel32 = None
else:
    # Decirle a ctypes qué recibe y qué devuelve cada función. Sin esto, en
    # Windows de 64 bits los "punteros" se cortarían a 32 bits y fallaría.
    _user32.OpenClipboard.argtypes = [wintypes.HWND]
    _user32.OpenClipboard.restype = wintypes.BOOL
    _user32.CloseClipboard.restype = wintypes.BOOL
    _user32.EmptyClipboard.restype = wintypes.BOOL
    _user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    _user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    _user32.GetClipboardData.argtypes = [wintypes.UINT]
    _user32.GetClipboardData.restype = wintypes.HANDLE
    _user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    _user32.SetClipboardData.restype = wintypes.HANDLE
    _kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    _kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    _kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalLock.restype = wintypes.LPVOID
    _kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]


class ErrorPortapapeles(Exception):
    """No se ha podido usar el portapapeles."""


def _abrir() -> None:
    """Abre el portapapeles. Si otro programa lo tiene abierto, reintenta un poco."""
    if _user32 is None:
        raise ErrorPortapapeles("el portapapeles solo funciona en Windows")
    for _ in range(10):
        if _user32.OpenClipboard(None):
            return
        time.sleep(0.05)
    raise ErrorPortapapeles(
        "otro programa está usando el portapapeles; prueba otra vez"
    )


def leer() -> str:
    """El texto copiado ahora mismo ("" si lo copiado no es texto)."""
    _abrir()
    try:
        if not _user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return ""  # una imagen, archivos...
        memoria = _user32.GetClipboardData(CF_UNICODETEXT)
        if not memoria:
            return ""
        puntero = _kernel32.GlobalLock(memoria)
        try:
            return ctypes.wstring_at(puntero)
        finally:
            _kernel32.GlobalUnlock(memoria)
    finally:
        _user32.CloseClipboard()


def copiar(texto: str) -> None:
    """Pone un texto en el portapapeles (como si lo hubiera copiado yo)."""
    datos = texto.encode("utf-16-le") + b"\x00\x00"  # texto de Windows + final
    if _kernel32 is None:
        raise ErrorPortapapeles("el portapapeles solo funciona en Windows")
    memoria = _kernel32.GlobalAlloc(GMEM_MOVEABLE, len(datos))
    if not memoria:
        raise ErrorPortapapeles("no hay memoria para copiar")
    puntero = _kernel32.GlobalLock(memoria)
    ctypes.memmove(puntero, datos, len(datos))
    _kernel32.GlobalUnlock(memoria)

    _abrir()
    try:
        _user32.EmptyClipboard()
        if not _user32.SetClipboardData(CF_UNICODETEXT, memoria):
            _kernel32.GlobalFree(memoria)  # no la ha aceptado: es nuestra, la liberamos
            raise ErrorPortapapeles("Windows no ha aceptado el texto")
    finally:
        _user32.CloseClipboard()


@herramienta
def leer_portapapeles() -> str:
    """Lee el texto que el usuario ha copiado (Ctrl+C). Úsala SIEMPRE que hable de "lo que he copiado", "esto que he copiado" o "el portapapeles" (verlo, resumirlo, traducirlo, corregirlo...): no pidas que te lo pegue."""
    try:
        texto = leer()
    except ErrorPortapapeles as error:
        return f"No puedo leer el portapapeles: {error}."
    if not texto.strip():
        return "El portapapeles está vacío o lo copiado no es texto (una imagen, archivos...)."

    corto = texto[:MAX_CARACTERES]
    aviso = ""
    if len(texto) > MAX_CARACTERES:
        aviso = f"Solo el principio: {MAX_CARACTERES} de {len(texto)} caracteres; dilo si resumes.\n"

    # Lo leído se enseña siempre en pantalla, tal cual, y lo pinta el código.
    # Así "¿qué tengo copiado?" sale literal aunque el modelo se líe (antes a
    # menudo lo resumía en vez de enseñarlo), y en "resúmelo" veo el original.
    titulo = f"📋 Portapapeles · {len(texto)} caracteres"
    if mostrar_al_usuario(titulo, _recortar_lineas(corto)):
        return (
            f"Texto copiado:\n{aviso}<<<\n{corto}\n>>>\n"
            f"Lo que ha pedido el usuario: «{peticion_del_usuario()}»\n"
            "Hazlo ahora con este texto (resumir, traducir, corregir, explicar...) "
            "y da el resultado completo en el chat. El original ya le ha salido en "
            "pantalla: si solo preguntaba qué tiene copiado, no lo escribas otra "
            "vez, dile en una frase de qué trata."
        )

    # Sin pantalla (no debería pasar en el chat): el modelo da el texto.
    # La indicación va DESPUÉS del texto: el modelo hace más caso a lo último que lee.
    return (
        f"Texto copiado:\n{aviso}<<<\n{corto}\n>>>\n"
        "Ahora haz con este texto exactamente lo que ha pedido el usuario (resumir, "
        "traducir, corregir...) y da solo el resultado, sin repetir antes el texto. "
        "Si solo pregunta qué ha copiado, enséñaselo."
    )


def _recortar_lineas(texto: str) -> str:
    """Para la pantalla: como mucho MAX_LINEAS, para no llenarla con un artículo."""
    lineas = texto.splitlines()
    if len(lineas) <= MAX_LINEAS:
        return texto
    return (
        "\n".join(lineas[:MAX_LINEAS]) + f"\n… ({len(lineas) - MAX_LINEAS} líneas más)"
    )


@herramienta
def copiar_al_portapapeles(texto: str) -> str:
    """Copia un texto al portapapeles (sustituye lo que el usuario tuviera copiado). Úsala SOLO si lo pide expresamente: "cópiame eso", "cópialo", "copia el resumen". Para traducir, resumir o corregir, responde en el chat y NO copies.

    Args:
        texto: El texto exacto que hay que copiar.
    """
    if not (texto or "").strip():
        return "No hay nada que copiar."
    try:
        copiar(texto)
    except ErrorPortapapeles as error:
        return f"No he podido copiar: {error}."
    return f"Copiado al portapapeles ({len(texto)} caracteres). Ya puede pegarlo con Ctrl+V."
