"""Tools to open programs and web pages.

For safety, only programs on the allow list are opened: the "apps" list of the
settings and the desktop shortcuts. Web pages only if they start with http://
or https://. That way the model can never run something it made up.
"""

import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

from echo.config import load_config
from echo.language import t
from echo.tools import DESCRIPTION_VALUES, tool

_CONFIG = load_config()


def _desktop_shortcuts() -> dict[str, str]:
    """Finds the shortcuts (.lnk and .url) on the user's desktop and the public one.

    Returns lowercase name -> path of the shortcut.
    Opening a shortcut is the same as double-clicking it.
    """
    desktops = [
        Path.home() / "Desktop",
        Path.home() / "OneDrive" / "Desktop",  # if OneDrive syncs the desktop
        Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
    ]
    shortcuts = {}
    for folder in desktops:
        if not folder.is_dir():
            continue
        for file in folder.iterdir():
            # Echo's own shortcut is skipped, so that it doesn't open itself.
            if file.suffix.lower() in (".lnk", ".url") and file.stem.lower() != "echo":
                shortcuts[file.stem.lower()] = str(file)
    return shortcuts


# Allow list: lowercase name -> what is opened.
# First the desktop and then the settings, so that if a name is in both places
# what the user wrote in the settings wins.
APPS = {}
if _CONFIG.get("desktop_shortcuts") and sys.platform == "win32":
    APPS.update(_desktop_shortcuts())
APPS.update({name.lower(): target for name, target in _CONFIG.get("apps", {}).items()})

# The browser chosen for web pages. If it's on the allow list its target is used
# ("chrome" -> chrome); if not, the name as it is. Empty = the system's default.
_browser = (_CONFIG.get("browser") or "").strip()
BROWSER = APPS.get(_browser.lower(), _browser)


def _open(target: str) -> None:
    """Opens a program or protocol with the operating system.

    Safe because 'target' always comes from the allow list, never from the model.
    """
    if sys.platform == "win32":
        os.startfile(target)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-a", target])
    else:
        subprocess.Popen([target])


@tool
def open_app(name: str) -> str:
    """Opens a program on the computer. Available programs: {apps}.

    Args:
        name: The program's name as it appears in the list of available ones.
    """
    target = APPS.get(name.strip().lower())
    if target is None:
        return t("apps.unknown", name=name, available=", ".join(APPS))
    _open(target)
    return t("apps.opened", name=name)


# The model only sees the description, so it's given the list of available
# programs to know which names it can use.
DESCRIPTION_VALUES["apps"] = ", ".join(APPS)


@tool
def open_website(address: str) -> str:
    """Opens a web page in the browser.

    Args:
        address: The web's address, for example youtube.com or https://www.wikipedia.org
    """
    address = address.strip()
    refusal = t("apps.bad_address", address=address)

    # A valid URL has no spaces or quotes. If it has them, it could sneak extra
    # options into the browser, so it's refused.
    if any(c.isspace() or c in "\"'<>" for c in address):
        return refusal

    # If it already has a scheme ("something:"), it must be http or https.
    # That rejects things like file:, javascript: or ms-settings:.
    scheme = urlparse(address).scheme.lower()
    if scheme and scheme not in ("http", "https") and "." not in scheme:
        return refusal
    if not scheme or "." in scheme:
        # "youtube.com" has no scheme: https:// is added
        address = "https://" + address

    # Final check: a web scheme and a domain with a dot (youtube.com).
    parts = urlparse(address)
    if parts.scheme not in ("http", "https") or "." not in (parts.hostname or ""):
        return refusal

    if BROWSER and sys.platform == "win32":
        # The chosen browser is opened with the address in quotes.
        os.startfile(BROWSER, arguments=f'"{address}"')
    else:
        webbrowser.open(address)
    return t("apps.opened_website", address=address)
