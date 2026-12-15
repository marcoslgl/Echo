"""Music and volume tools.

Music: Echo talks to Windows' media panel (the one that shows up when changing
the volume, "SMTC") through the winrt library. It works with any player that
shows up there: Spotify, YouTube in the browser, etc. That way it knows what's
playing, whether it's paused and which second it's at.

Volume: Echo presses Windows' volume keys, as if the user pressed them.
"""

import asyncio
import ctypes
import sys
import time
from datetime import datetime, timezone

from echo.language import t
from echo.tools import tool

if sys.platform == "win32":
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    )
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
    )

# Windows virtual key codes.
# https://learn.microsoft.com/windows/win32/inputdev/virtual-key-codes
KEY_PLAY_PAUSE = 0xB3
KEY_MUTE = 0xAD
KEY_VOLUME_DOWN = 0xAE
KEY_VOLUME_UP = 0xAF

# Each press of the volume keys changes it by 2 %.
VOLUME_STEP = 2

# If the song has been playing for more than these seconds, "previous" only
# restarts it (that's how Spotify and almost every player work).
RESTART_SECONDS = 3

# Repeat modes (Windows' MediaPlaybackAutoRepeatMode enum).
NO_REPEAT, REPEAT_SONG, REPEAT_LIST = 0, 1, 2

# Words the model sometimes uses instead of the exact action (also the Spanish
# actions used up to v0.6).
SYNONYMS = {
    "resume": "play",
    "continue": "play",
    "reproducir": "play",
    "reanudar": "play",
    "continuar": "play",
    "stop": "pause",
    "pausar": "pause",
    "parar": "pause",
    "detener": "pause",
    "pausa": "pause",
    "skip": "next",
    "next_song": "next",
    "siguiente": "next",
    "saltar": "next",
    "previous_song": "previous",
    "back": "previous",
    "anterior": "previous",
    "from_the_start": "restart",
    "desde_el_principio": "restart",
    "reiniciar": "restart",
    "aleatorio_si": "shuffle_on",
    "aleatorio_no": "shuffle_off",
    "repetir_cancion": "repeat_song",
    "repetir_lista": "repeat_list",
    "no_repetir": "repeat_off",
    # volume
    "subir": "up",
    "bajar": "down",
    "fijar": "set",
    "silenciar": "mute",
    "activar_sonido": "unmute",
}

# Pause between keys that must go in order (if they're too close together,
# Windows skips some).
PAUSE_BETWEEN_KEYS = 0.15


def _action(text: str) -> str:
    """What the model sends -> the exact action ("Next song" -> "next")."""
    action = (text or "").strip().lower().replace(" ", "_")
    return SYNONYMS.get(action, action)


# ---------------------------------------------------------------- keys


def _press_key(code: int, times: int = 1) -> None:
    """Presses and releases a key, as if the user pressed it on the keyboard."""
    extended, release = 0x1, 0x2  # media keys are "extended"
    for _ in range(times):
        ctypes.windll.user32.keybd_event(code, 0, extended, 0)
        ctypes.windll.user32.keybd_event(code, 0, extended | release, 0)
        time.sleep(0.01)


# ---------------------------------------------------------------- music


async def _current_session():
    """The active media session (what shows up in the panel), or None."""
    manager = await MediaManager.request_async()
    return manager.get_current_session()


def _app_name(session) -> str:
    """'SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify' -> 'Spotify'."""
    return session.source_app_user_model_id.split("!")[-1].removesuffix(".exe")


def _is_playing(session) -> bool:
    return session.get_playback_info().playback_status == PlaybackStatus.PLAYING


def _current_second(session) -> float:
    """Which second the song is at.

    Windows keeps the position from the last time the player reported it; if
    it's playing, the time since then is added.
    """
    timeline = session.get_timeline_properties()
    seconds = timeline.position.total_seconds()
    if _is_playing(session):
        seconds += (
            datetime.now(timezone.utc) - timeline.last_updated_time
        ).total_seconds()
    return seconds


async def _control(action: str) -> str:
    session = await _current_session()
    if session is None:
        if action == "play":
            # Without an active player: the ▶ key usually resumes the last one used.
            _press_key(KEY_PLAY_PAUSE)
            return t("media.pressed_play")
        return t("media.no_player")

    app = _app_name(session)
    if action == "play":
        await session.try_play_async()
        return t("media.playing", app=app)
    if action == "pause":
        await session.try_pause_async()
        return t("media.paused", app=app)
    if action == "next":
        await session.try_skip_next_async()
        return t("media.next")
    if action == "previous":
        # If it's been playing a while, the first "previous" only restarts the
        # song: it must be asked twice to really go back to the previous one.
        if _current_second(session) > RESTART_SECONDS:
            await session.try_skip_previous_async()
            await asyncio.sleep(0.6)
        await session.try_skip_previous_async()
        return t("media.previous")
    if action == "restart":
        await session.try_change_playback_position_async(0)
        return t("media.restart")
    if action in ("shuffle_on", "shuffle_off"):
        on = action == "shuffle_on"
        await session.try_change_shuffle_active_async(on)
        return t("media.shuffle_on" if on else "media.shuffle_off")
    if action == "repeat_song":
        await session.try_change_auto_repeat_mode_async(REPEAT_SONG)
        return t("media.repeat_song")
    if action == "repeat_list":
        await session.try_change_auto_repeat_mode_async(REPEAT_LIST)
        return t("media.repeat_list")
    if action == "repeat_off":
        await session.try_change_auto_repeat_mode_async(NO_REPEAT)
        return t("media.repeat_off")
    return t("media.bad_action", action=action)


@tool
def control_music(action: str) -> str:
    """Controls the music or video playing on the computer (Spotify, YouTube...). Use it to pause, resume, unpause, put on or continue the music, skip a song, go back to the previous one, start the song again, shuffle and repeat.

    Args:
        action: One of: "play" (also to resume, unpause or put on music without saying which), "pause", "next", "previous", "restart", "shuffle_on", "shuffle_off", "repeat_song", "repeat_list", "repeat_off".
    """
    if sys.platform != "win32":
        return t("media.only_windows")
    return asyncio.run(_control(_action(action)))


async def _now_playing() -> str:
    session = await _current_session()
    if session is None:
        return t("media.no_player")
    data = await session.try_get_media_properties_async()
    song = data.title or t("media.untitled")
    if data.artist:
        song = t("media.by", song=song, artist=data.artist)
    state = "media.is_playing" if _is_playing(session) else "media.is_paused"
    return t(state, song=song, app=_app_name(session))


@tool
def now_playing() -> str:
    """Says which song or video is playing (title and artist) and whether it's paused. Use it when asked which song it is, who sings it or what's playing."""
    if sys.platform != "win32":
        return t("media.only_windows")
    return asyncio.run(_now_playing())


# ---------------------------------------------------------------- volume


def _unmute() -> None:
    """On Windows, turning the volume up always unmutes. It's turned up a step
    and down again: it ends up with sound and at the same volume as before."""
    _press_key(KEY_VOLUME_UP)
    time.sleep(PAUSE_BETWEEN_KEYS)
    _press_key(KEY_VOLUME_DOWN)
    time.sleep(PAUSE_BETWEEN_KEYS)


@tool
def set_volume(action: str, percent: int = 0) -> str:
    """Changes the computer's general volume: up, down, to a percentage, mute or unmute.

    Args:
        action: One of: "up", "down", "set" (to an exact percentage), "mute", "unmute".
        percent: For "set", the final volume (0 to 100). For "up" or "down", how much (10 if they don't say). For the rest, 0.
    """
    if sys.platform != "win32":
        return t("media.only_windows")
    action = _action(action)
    try:
        percent = max(0, min(int(percent), 100))
    except (TypeError, ValueError):
        percent = 0
    steps = round(percent / VOLUME_STEP)

    if action == "up":
        _press_key(KEY_VOLUME_UP, steps or 5)
        return t("media.volume_up", percent=(steps or 5) * VOLUME_STEP)
    if action == "down":
        _press_key(KEY_VOLUME_DOWN, steps or 5)
        return t("media.volume_down", percent=(steps or 5) * VOLUME_STEP)
    if action == "set":
        # Without knowing the current volume: all the way down and up just enough.
        _press_key(KEY_VOLUME_DOWN, 100 // VOLUME_STEP)
        _press_key(KEY_VOLUME_UP, steps)
        return t("media.volume_set", percent=steps * VOLUME_STEP)
    if action == "mute":
        _unmute()  # so that the next "mute" surely mutes
        _press_key(KEY_MUTE)
        return t("media.muted")
    if action == "unmute":
        _unmute()
        return t("media.unmuted")
    return t("media.bad_volume_action", action=action)
