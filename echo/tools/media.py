"""Herramientas de música y volumen.

Música: Echo habla con el panel multimedia de Windows (el que sale al subir el
volumen, en inglés "SMTC") mediante la librería winrt. Funciona con cualquier
reproductor que aparezca ahí: Spotify, YouTube en el navegador, etc. Así sabe
qué suena, si está en pausa y por qué segundo va.

Volumen: Echo pulsa las teclas de volumen de Windows, como si las tocara yo.
"""

import asyncio
import ctypes
import sys
import time
from datetime import datetime, timezone

from echo.tools import herramienta

if sys.platform == "win32":
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as GestorMultimedia,
    )
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as EstadoReproduccion,
    )

# Códigos de tecla virtual de Windows.
# https://learn.microsoft.com/es-es/windows/win32/inputdev/virtual-key-codes
TECLA_PLAY_PAUSA = 0xB3
TECLA_SILENCIO = 0xAD
TECLA_BAJAR_VOLUMEN = 0xAE
TECLA_SUBIR_VOLUMEN = 0xAF

# Cada pulsación de las teclas de volumen lo cambia un 2 %.
PASO_VOLUMEN = 2

# Si la canción lleva más de estos segundos, "anterior" solo la reinicia
# (así funcionan Spotify y casi todos los reproductores).
SEGUNDOS_REINICIO = 3

# Modos de repetición (enum MediaPlaybackAutoRepeatMode de Windows).
NO_REPETIR, REPETIR_CANCION, REPETIR_LISTA = 0, 1, 2

# Palabras que el modelo a veces usa en vez de la acción exacta.
SINONIMOS = {
    "reanudar": "reproducir",
    "continuar": "reproducir",
    "play": "reproducir",
    "parar": "pausar",
    "detener": "pausar",
    "pausa": "pausar",
    "pause": "pausar",
    "siguiente_cancion": "siguiente",
    "saltar": "siguiente",
    "next": "siguiente",
    "anterior_cancion": "anterior",
    "previous": "anterior",
    "reiniciar": "desde_el_principio",
}

# Pausa entre teclas que deben ir en orden (si van muy seguidas, Windows
# se salta alguna).
PAUSA_ENTRE_TECLAS = 0.15


# ---------------------------------------------------------------- teclas


def _pulsar_tecla(codigo: int, veces: int = 1) -> None:
    """Pulsa y suelta una tecla, como si la tocara yo en el teclado."""
    extendida, soltar = 0x1, 0x2  # las teclas multimedia son "extendidas"
    for _ in range(veces):
        ctypes.windll.user32.keybd_event(codigo, 0, extendida, 0)
        ctypes.windll.user32.keybd_event(codigo, 0, extendida | soltar, 0)
        time.sleep(0.01)


# ---------------------------------------------------------------- música


async def _sesion_actual():
    """La sesión multimedia activa (lo que sale en el panel), o None."""
    gestor = await GestorMultimedia.request_async()
    return gestor.get_current_session()


def _nombre_app(sesion) -> str:
    """'SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify' -> 'Spotify'."""
    return sesion.source_app_user_model_id.split("!")[-1].removesuffix(".exe")


def _esta_sonando(sesion) -> bool:
    return sesion.get_playback_info().playback_status == EstadoReproduccion.PLAYING


def _segundo_actual(sesion) -> float:
    """Por qué segundo va la canción.

    Windows guarda la posición de la última vez que el reproductor la avisó;
    si está sonando, le sumamos el tiempo que ha pasado desde entonces.
    """
    linea = sesion.get_timeline_properties()
    segundos = linea.position.total_seconds()
    if _esta_sonando(sesion):
        segundos += (
            datetime.now(timezone.utc) - linea.last_updated_time
        ).total_seconds()
    return segundos


async def _controlar(accion: str) -> str:
    sesion = await _sesion_actual()
    if sesion is None:
        if accion == "reproducir":
            # Sin reproductor activo: la tecla ▶ suele reanudar el último usado.
            _pulsar_tecla(TECLA_PLAY_PAUSA)
            return "No había nada en pausa; he pulsado reproducir."
        return "No hay ningún reproductor de música abierto."

    app = _nombre_app(sesion)
    if accion == "reproducir":
        await sesion.try_play_async()
        return f"Reproduciendo en {app}."
    if accion == "pausar":
        await sesion.try_pause_async()
        return f"Pausado en {app}."
    if accion == "siguiente":
        await sesion.try_skip_next_async()
        return "Siguiente canción."
    if accion == "anterior":
        # Si ya lleva un rato, el primer "anterior" solo reinicia la canción:
        # hay que pedirlo dos veces para volver de verdad a la anterior.
        if _segundo_actual(sesion) > SEGUNDOS_REINICIO:
            await sesion.try_skip_previous_async()
            await asyncio.sleep(0.6)
        await sesion.try_skip_previous_async()
        return "Canción anterior."
    if accion == "desde_el_principio":
        await sesion.try_change_playback_position_async(0)
        return "Canción desde el principio."
    if accion in ("aleatorio_si", "aleatorio_no"):
        activar = accion == "aleatorio_si"
        await sesion.try_change_shuffle_active_async(activar)
        return "Modo aleatorio activado." if activar else "Modo aleatorio desactivado."
    if accion == "repetir_cancion":
        await sesion.try_change_auto_repeat_mode_async(REPETIR_CANCION)
        return "Repitiendo esta canción."
    if accion == "repetir_lista":
        await sesion.try_change_auto_repeat_mode_async(REPETIR_LISTA)
        return "Repitiendo la lista."
    if accion == "no_repetir":
        await sesion.try_change_auto_repeat_mode_async(NO_REPETIR)
        return "Sin repetir."
    return (
        f"Acción '{accion}' no válida. Usa: reproducir, pausar, siguiente, anterior, "
        "desde_el_principio, aleatorio_si, aleatorio_no, repetir_cancion, "
        "repetir_lista o no_repetir."
    )


@herramienta
def controlar_musica(accion: str) -> str:
    """Controla la música o el vídeo que suena en el ordenador (Spotify, YouTube...). Úsala para pausar, reanudar, quitar la pausa, poner o seguir con la música, pasar de canción, volver a la anterior, empezar la canción de nuevo, el modo aleatorio y repetir.

    Args:
        accion: Una de: "reproducir" (también para reanudar, quitar la pausa o poner música sin decir cuál), "pausar", "siguiente", "anterior", "desde_el_principio", "aleatorio_si", "aleatorio_no", "repetir_cancion", "repetir_lista", "no_repetir".
    """
    if sys.platform != "win32":
        return "De momento solo sé controlar la música en Windows."
    accion = (accion or "").strip().lower().replace(" ", "_")
    return asyncio.run(_controlar(SINONIMOS.get(accion, accion)))


async def _que_suena() -> str:
    sesion = await _sesion_actual()
    if sesion is None:
        return "No hay ningún reproductor de música abierto."
    datos = await sesion.try_get_media_properties_async()
    cancion = datos.title or "algo sin título"
    if datos.artist:
        cancion += f", de {datos.artist}"
    estado = "Está sonando" if _esta_sonando(sesion) else "Está en pausa"
    return f"{estado} {cancion}, en {_nombre_app(sesion)}."


@herramienta
def que_suena() -> str:
    """Dice qué canción o vídeo está sonando (título y artista) y si está en pausa. Úsala cuando pregunten qué canción es, quién la canta o qué está sonando."""
    if sys.platform != "win32":
        return "De momento solo sé ver qué suena en Windows."
    return asyncio.run(_que_suena())


# ---------------------------------------------------------------- volumen


def _quitar_silencio() -> None:
    """En Windows, subir el volumen siempre quita el silencio. Subimos un paso
    y lo bajamos: queda con sonido y al mismo volumen que estaba."""
    _pulsar_tecla(TECLA_SUBIR_VOLUMEN)
    time.sleep(PAUSA_ENTRE_TECLAS)
    _pulsar_tecla(TECLA_BAJAR_VOLUMEN)
    time.sleep(PAUSA_ENTRE_TECLAS)


@herramienta
def ajustar_volumen(accion: str, porcentaje: int = 0) -> str:
    """Cambia el volumen general del ordenador: subir, bajar, ponerlo a un porcentaje, silenciarlo o quitar el silencio.

    Args:
        accion: Una de: "subir", "bajar", "fijar" (ponerlo a un porcentaje exacto), "silenciar", "activar_sonido".
        porcentaje: Para "fijar", el volumen final (0 a 100). Para "subir" o "bajar", cuánto (10 si no lo dicen). Para el resto, 0.
    """
    if sys.platform != "win32":
        return "De momento solo sé cambiar el volumen en Windows."
    accion = (accion or "").strip().lower()
    try:
        porcentaje = max(0, min(int(porcentaje), 100))
    except (TypeError, ValueError):
        porcentaje = 0
    pasos = round(porcentaje / PASO_VOLUMEN)

    if accion == "subir":
        _pulsar_tecla(TECLA_SUBIR_VOLUMEN, pasos or 5)
        return f"He subido el volumen un {(pasos or 5) * PASO_VOLUMEN} %."
    if accion == "bajar":
        _pulsar_tecla(TECLA_BAJAR_VOLUMEN, pasos or 5)
        return f"He bajado el volumen un {(pasos or 5) * PASO_VOLUMEN} %."
    if accion == "fijar":
        # Sin saber el volumen actual: lo bajamos del todo y subimos lo justo.
        _pulsar_tecla(TECLA_BAJAR_VOLUMEN, 100 // PASO_VOLUMEN)
        _pulsar_tecla(TECLA_SUBIR_VOLUMEN, pasos)
        return f"Volumen al {pasos * PASO_VOLUMEN} %."
    if accion == "silenciar":
        _quitar_silencio()  # así el siguiente "silencio" seguro que silencia
        _pulsar_tecla(TECLA_SILENCIO)
        return "Ordenador silenciado."
    if accion == "activar_sonido":
        _quitar_silencio()
        return "Sonido activado."
    return f"Acción '{accion}' no válida."
