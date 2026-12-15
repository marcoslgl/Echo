"""Tools to put on Spotify whatever the user asks for: songs, artists, albums,
playlists or their liked songs, and to add songs to the queue.

Uses Spotify's official API (needs Premium) with the spotipy library.
- The Client ID goes in .env (never committed).
- Login with PKCE: the app's "secret" isn't needed. The first time the browser
  opens to give Echo permission; the permission is stored in
  data/spotify_token.json (never committed) and renews itself.
- Privacy: the searches and orders travel to Spotify's servers.

Pause, next, volume... are still in media.py, which doesn't need the API.
"""

import os
import platform
import sys
import time
from functools import cache

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyPKCE

from echo.config import DATA, ROOT
from echo.language import t
from echo.tools import tool

load_dotenv(ROOT / ".env")  # puts the variables of .env in os.environ

# Must match the app's "Redirect URI" in Spotify for Developers.
REDIRECT_URI = "http://127.0.0.1:8888/callback"
TOKEN_FILE = DATA / "spotify_token.json"

# Permissions Echo asks for: seeing and controlling playback, and reading the
# user's playlists and liked songs. Nothing that changes the account.
SCOPES = (
    "user-read-playback-state user-modify-playback-state "
    "playlist-read-private user-library-read"
)

# How the model calls each kind -> how Spotify calls it.
KINDS = {
    "song": "track",
    "artist": "artist",
    "album": "album",
    "playlist": "playlist",
}
# The Spanish kinds used up to v0.6 (and that the model may still send).
SPANISH_KINDS = {"cancion": "song", "artista": "artist", "me_gusta": "liked"}


@cache  # created once and reused
def _spotify() -> spotipy.Spotify | None:
    """An already authorised Spotify client, or None if there's no Client ID in .env."""
    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "").strip()
    if not client_id:
        return None
    TOKEN_FILE.parent.mkdir(exist_ok=True)
    authorization = SpotifyPKCE(
        client_id=client_id,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=str(TOKEN_FILE),
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=authorization, requests_timeout=10)


def _device(sp: spotipy.Spotify) -> str | None:
    """Where the music will play.

    1. Wherever the user is listening right now (the active device).
    2. If not, THIS computer. If Spotify is closed, it's opened and waited for
       until it shows up. A phone the user isn't using is never chosen.
    """
    this_pc = platform.node().lower()
    for attempt in range(10):
        devices = sp.devices()["devices"]
        active = next((d for d in devices if d["is_active"]), None)
        computers = [d for d in devices if d["type"] == "Computer"]
        # The computer named like this one is preferred; if not, any.
        computer = next(
            (d for d in computers if d["name"].lower() == this_pc),
            computers[0] if computers else None,
        )
        chosen = active or computer
        if chosen:
            return chosen["id"]
        if attempt == 0 and sys.platform == "win32":
            os.startfile("spotify:")  # opens the Spotify app
        time.sleep(1.5)
    return None


def _search(sp: spotipy.Spotify, text: str, kind: str) -> dict | None:
    """The first result of searching 'text' on Spotify, or None."""
    key = KINDS[kind]
    results = sp.search(q=text, type=key, limit=1)
    items = [i for i in results[key + "s"]["items"] if i]
    return items[0] if items else None


def _my_playlist(sp: spotipy.Spotify, text: str) -> dict | None:
    """Looks among the user's OWN playlists for one whose name contains 'text'."""
    wanted = text.lower()
    page = sp.current_user_playlists(limit=50)
    while page:
        for playlist in page["items"]:
            if playlist and wanted in playlist["name"].lower():
                return playlist
        page = sp.next(page) if page["next"] else None
    return None


def _describe(item: dict, kind: str) -> str:
    """'Scarface, de James Gabarres' / 'música de Camin' / 'la playlist Gym'."""
    if kind in ("song", "album"):
        artists = ", ".join(a["name"] for a in item["artists"])
        return t("spotify.by", name=item["name"], artists=artists)
    if kind == "artist":
        return t("spotify.music_by", name=item["name"])
    return t("spotify.the_playlist", name=item["name"])


@tool
def play_on_spotify(search: str = "", kind: str = "song") -> str:
    """Puts on Spotify a specific song, artist, album or playlist, or the user's liked songs. Use it when they say WHAT they want to listen to. To pause, skip a song or resume without saying what, use control_music.

    Args:
        search: What to search for. For songs and albums ALWAYS include the artist if they say it, for example "Scarface James Gabarres" or "Un Verano Sin Ti Bad Bunny". For artists, their name ("Camin"); for playlists, its name ("gym"). Empty ("") for kind liked.
        kind: One of: "song", "artist", "album", "playlist" (looks among the user's own first) or "liked" (the user's liked songs).
    """
    sp = _spotify()
    if sp is None:
        return t("spotify.not_configured")

    kind = (kind or "").strip().lower().replace("ó", "o").replace("í", "i")
    kind = SPANISH_KINDS.get(kind, kind)
    search = (search or "").strip()
    if kind != "liked" and kind not in KINDS:
        return t("spotify.bad_kind")
    if kind != "liked" and not search:
        return t("spotify.missing")

    if kind == "liked":
        user = sp.current_user()["id"]
        context, description = f"spotify:user:{user}:collection", t("spotify.liked")
        item = None
    else:
        item = _my_playlist(sp, search) if kind == "playlist" else None
        item = item or _search(sp, search, kind)
        if item is None:
            return t("spotify.nothing", search=search)
        context, description = item["uri"], _describe(item, kind)

    device = _device(sp)
    if device is None:
        return t("spotify.no_device")

    if kind == "song":
        # A single song (uris=[...]) doesn't play in the Windows app: it's put
        # inside its album, starting with it. That way, when it ends, the
        # album goes on instead of stopping.
        sp.start_playback(
            device_id=device,
            context_uri=item["album"]["uri"],
            offset={"uri": context},
        )
    else:
        sp.start_playback(device_id=device, context_uri=context)
    return t("spotify.playing", description=description)


@tool
def add_to_queue(search: str) -> str:
    """Adds a song to the Spotify queue, to play after the current one. Use it when asked to add a song or to play one next.

    Args:
        search: The song to search for, better with the artist, for example "Santo Camin".
    """
    sp = _spotify()
    if sp is None:
        return t("spotify.not_configured")
    song = _search(sp, (search or "").strip(), "song")
    if song is None:
        return t("spotify.song_not_found", search=search)
    device = _device(sp)
    if device is None:
        return t("spotify.no_device_short")
    sp.add_to_queue(song["uri"], device_id=device)
    return t("spotify.queued", description=_describe(song, "song"))
