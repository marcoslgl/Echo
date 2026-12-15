"""Opening Ollama if it's closed, and closing it on exit if Echo opened it.

Echo starts the Ollama server (`ollama serve`) in the background, without a
window. When Echo closes, it only closes the Ollama it opened: if it was
already open (e.g. from the icon next to the clock), it's left as it was.
"""

import os
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx  # comes with the ollama library
import psutil

from echo.config import LOGS

# How long, at most, to wait for Ollama to be ready after opening it.
MAX_WAIT = 60  # seconds

LOCAL = ("localhost", "127.0.0.1")


def is_open(host: str) -> bool:
    """Is Ollama open? At once: it checks whether something listens on its port.

    Asking it directly (answers()) takes ~4 s if it's closed, because Windows
    retries refused connections before giving up.
    """
    address = urlparse(host)
    if address.hostname not in LOCAL:
        return answers(host)  # on another computer: asking is the only way
    port = address.port or 11434
    return any(
        c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port
        for c in psutil.net_connections("tcp")
    )


def answers(host: str) -> bool:
    """Is Ollama open and answering at that address?"""
    try:
        return httpx.get(f"{host}/api/version", timeout=2).is_success
    except httpx.HTTPError:
        return False


def _executable() -> str | None:
    """Where ollama.exe is: in the PATH or where its installer puts it."""
    found = shutil.which("ollama")
    if found:
        return found
    installed = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe"
    return str(installed) if installed.exists() else None


def start(host: str) -> subprocess.Popen | None:
    """Opens Ollama in the background, without waiting for it to be ready (for
    that, wait()). Returns the process to close it later, or None if it can't
    be opened (not installed, or a server on another computer)."""
    if urlparse(host).hostname not in LOCAL:
        return None  # an Ollama on another computer can't be opened from here
    executable = _executable()
    if executable is None:
        return None

    # What Ollama writes goes to logs/ollama.log (in case something must be checked).
    log = LOGS / "ollama.log"
    log.parent.mkdir(exist_ok=True)
    with log.open("a", encoding="utf-8") as output:
        return subprocess.Popen(
            [executable, "serve"],
            stdout=output,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            # Without opening another console window.
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )


def wait(host: str, process: subprocess.Popen) -> bool:
    """Waits for the Ollama just opened to answer. On startup it takes about
    15 s looking for the graphics card. False if it closes by itself or never
    answers."""
    limit = time.monotonic() + MAX_WAIT
    while time.monotonic() < limit:
        if answers(host):
            return True
        if process.poll() is not None:
            return False  # it closed by itself: it couldn't start
        time.sleep(0.5)
    return False


def stop(process: subprocess.Popen | None) -> None:
    """Closes the Ollama Echo opened (if it opened none, does nothing)."""
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
