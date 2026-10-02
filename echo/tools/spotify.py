"""Herramientas para poner en Spotify lo que pida: canciones, artistas, álbumes,
playlists o mis "Me gusta", y añadir canciones a la cola.

Usa la API oficial de Spotify (necesita Premium) con la librería spotipy.
- El Client ID va en .env (no se sube a git).
- Inicio de sesión con PKCE: no hace falta el "secreto" de la app. La primera
  vez se abre el navegador para darle permiso a Echo; el permiso se guarda en
  data/spotify_token.json (no se sube a git) y se renueva solo.
- Privacidad: las búsquedas y órdenes viajan a los servidores de Spotify.

Pausar, siguiente, volumen... siguen en media.py, que no necesita la API.
"""

import os
import platform
import sys
import time
from functools import cache

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyPKCE

from echo.config import RAIZ
from echo.tools import herramienta

load_dotenv(RAIZ / ".env")  # mete las variables de .env en os.environ

# Tiene que coincidir con la "Redirect URI" de la app en Spotify for Developers.
REDIRECT_URI = "http://127.0.0.1:8888/callback"
ARCHIVO_PERMISO = RAIZ / "data" / "spotify_token.json"

# Permisos que pide Echo: ver y controlar la reproducción, y leer mis
# playlists y mis "Me gusta". Nada de modificar mi cuenta.
PERMISOS = (
    "user-read-playback-state user-modify-playback-state "
    "playlist-read-private user-library-read"
)

# Cómo llama el modelo a cada tipo -> cómo lo llama Spotify.
TIPOS = {
    "cancion": "track",
    "artista": "artist",
    "album": "album",
    "playlist": "playlist",
}


@cache  # se crea una sola vez y se reutiliza
def _spotify() -> spotipy.Spotify | None:
    """Cliente de Spotify ya autorizado, o None si no hay Client ID en .env."""
    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "").strip()
    if not client_id:
        return None
    ARCHIVO_PERMISO.parent.mkdir(exist_ok=True)
    autorizacion = SpotifyPKCE(
        client_id=client_id,
        redirect_uri=REDIRECT_URI,
        scope=PERMISOS,
        cache_path=str(ARCHIVO_PERMISO),
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=autorizacion, requests_timeout=10)


def _dispositivo(sp: spotipy.Spotify) -> str | None:
    """Dónde sonará la música.

    1. Donde esté escuchando ahora mismo (el dispositivo activo).
    2. Si no, ESTE ordenador. Si Spotify está cerrado, lo abrimos y esperamos
       a que aparezca. Nunca se elige un móvil que no estoy usando.
    """
    este_pc = platform.node().lower()
    for intento in range(10):
        dispositivos = sp.devices()["devices"]
        activo = next((d for d in dispositivos if d["is_active"]), None)
        ordenadores = [d for d in dispositivos if d["type"] == "Computer"]
        # Preferimos el ordenador que se llama como este; si no, cualquiera.
        ordenador = next(
            (d for d in ordenadores if d["name"].lower() == este_pc),
            ordenadores[0] if ordenadores else None,
        )
        elegido = activo or ordenador
        if elegido:
            return elegido["id"]
        if intento == 0 and sys.platform == "win32":
            os.startfile("spotify:")  # abre la app de Spotify
        time.sleep(1.5)
    return None


def _buscar(sp: spotipy.Spotify, texto: str, tipo: str) -> dict | None:
    """Primer resultado de buscar 'texto' en Spotify, o None."""
    clave = TIPOS[tipo]
    resultados = sp.search(q=texto, type=clave, limit=1)
    elementos = [e for e in resultados[clave + "s"]["items"] if e]
    return elementos[0] if elementos else None


def _mi_playlist(sp: spotipy.Spotify, texto: str) -> dict | None:
    """Busca entre MIS playlists una cuyo nombre contenga 'texto'."""
    buscado = texto.lower()
    pagina = sp.current_user_playlists(limit=50)
    while pagina:
        for playlist in pagina["items"]:
            if playlist and buscado in playlist["name"].lower():
                return playlist
        pagina = sp.next(pagina) if pagina["next"] else None
    return None


def _describir(elemento: dict, tipo: str) -> str:
    """'Scarface, de James Gabarres' / 'el artista Camin' / 'la playlist Gym'."""
    if tipo in ("cancion", "album"):
        artistas = ", ".join(a["name"] for a in elemento["artists"])
        return f"{elemento['name']}, de {artistas}"
    if tipo == "artista":
        return f"música de {elemento['name']}"
    return f"la playlist {elemento['name']}"


@herramienta
def poner_en_spotify(busqueda: str = "", tipo: str = "cancion") -> str:
    """Pone en Spotify una canción, un artista, un álbum o una playlist concretos, o mis canciones que me gustan. Úsala cuando digan QUÉ quieren escuchar. Para pausar, pasar de canción o reanudar sin decir qué, usa controlar_musica.

    Args:
        busqueda: Lo que hay que buscar. Para canciones y álbumes incluye SIEMPRE el artista si lo dicen, por ejemplo "Scarface James Gabarres" o "Un Verano Sin Ti Bad Bunny". Para artistas, su nombre ("Camin"); para playlists, su nombre ("gym"). Vacío ("") para tipo me_gusta.
        tipo: Uno de: "cancion", "artista", "album", "playlist" (busca primero entre las mías) o "me_gusta" (mis canciones que me gustan).
    """
    sp = _spotify()
    if sp is None:
        return (
            "Spotify no está configurado: falta SPOTIFY_CLIENT_ID en el archivo .env."
        )
    tipo = (tipo or "").strip().lower().replace("ó", "o").replace("í", "i")
    busqueda = (busqueda or "").strip()
    if tipo != "me_gusta" and tipo not in TIPOS:
        return "Tipo no válido. Usa cancion, artista, album, playlist o me_gusta."
    if tipo != "me_gusta" and not busqueda:
        return "Falta qué buscar."

    if tipo == "me_gusta":
        usuario = sp.current_user()["id"]
        contexto, descripcion = (
            f"spotify:user:{usuario}:collection",
            "tus canciones que te gustan",
        )
        elemento = None
    else:
        elemento = _mi_playlist(sp, busqueda) if tipo == "playlist" else None
        elemento = elemento or _buscar(sp, busqueda, tipo)
        if elemento is None:
            return f"No he encontrado nada en Spotify para '{busqueda}'."
        contexto, descripcion = elemento["uri"], _describir(elemento, tipo)

    dispositivo = _dispositivo(sp)
    if dispositivo is None:
        return "No encuentro ningún Spotify abierto donde ponerlo. Abre Spotify y repítelo."

    if tipo == "cancion":
        # Una canción suelta (uris=[...]) no suena en la app de Windows: la
        # ponemos dentro de su álbum, empezando por ella. Así además, al
        # terminar, sigue el álbum en vez de pararse.
        sp.start_playback(
            device_id=dispositivo,
            context_uri=elemento["album"]["uri"],
            offset={"uri": contexto},
        )
    else:
        sp.start_playback(device_id=dispositivo, context_uri=contexto)
    return f"Poniendo {descripcion}."


@herramienta
def anadir_a_la_cola(busqueda: str) -> str:
    """Añade una canción a la cola de Spotify, para que suene después de la actual. Úsala cuando pidan añadir o poner a continuación una canción.

    Args:
        busqueda: Canción a buscar, mejor con el artista, por ejemplo "Santo Camin".
    """
    sp = _spotify()
    if sp is None:
        return (
            "Spotify no está configurado: falta SPOTIFY_CLIENT_ID en el archivo .env."
        )
    cancion = _buscar(sp, (busqueda or "").strip(), "cancion")
    if cancion is None:
        return f"No he encontrado la canción '{busqueda}'."
    dispositivo = _dispositivo(sp)
    if dispositivo is None:
        return "No encuentro ningún Spotify abierto. Abre Spotify y repítelo."
    sp.add_to_queue(cancion["uri"], device_id=dispositivo)
    return f"Añadida a la cola: {_describir(cancion, 'cancion')}."
