"""Tool to close programs.

First it tries to close it nicely (like pressing the X), without asking: if
there's something unsaved, the program itself asks. If it doesn't close, it
asks the user whether to force it; forcing never happens without a yes.

It only closes programs from the same allow list that can be opened.
The problem is knowing which process (.exe) belongs to each name: for example
"visual studio code" is Code.exe and "calculadora" is CalculatorApp.exe. To
find out, several clues are put together (see _candidate_processes).
"""

import os
import re
import subprocess
import sys
from functools import cache
from pathlib import Path

import psutil

from echo.language import t
from echo.tools import DESCRIPTION_VALUES, ask_user, tool
from echo.tools.apps import APPS

# Processes that are never closed: the Explorer (the taskbar would go), Echo
# itself, Ollama, the terminals and system processes.
PROTECTED = {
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

# Names on the allow list that open the Explorer: never closed (see PROTECTED).
NOT_CLOSABLE = {"explorador de archivos", "file explorer"}

# Windows programs whose process isn't named like their command.
KNOWN_PROCESSES = {
    "calc": "calculatorapp",
    "ms-settings:": "systemsettings",
}

# Seconds to wait for a program to close nicely.
CLOSE_WAIT = 4


def _normalize(text: str) -> str:
    """'GitHub Desktop.exe' -> 'githubdesktopexe'. That way names are compared
    regardless of case, spaces and dots."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


@cache
def _shortcut_targets() -> dict[str, str]:
    """Finds out which .exe each shortcut (.lnk) of the allow list points to.

    Python can't read .lnk files by itself, so Windows is asked with a single
    PowerShell call. With @cache it's only done the first time.
    Returns path of the shortcut -> name of the .exe (without extension).
    """
    shortcuts = [target for target in APPS.values() if target.lower().endswith(".lnk")]
    if sys.platform != "win32" or not shortcuts:
        return {}
    # Single quotes are escaped by doubling them inside PowerShell.
    listed = ",".join("'" + path.replace("'", "''") + "'" for path in shortcuts)
    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"foreach ($r in @({listed})) {{ $r + '|' + $ws.CreateShortcut($r).TargetPath }}"
    )
    output = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    ).stdout
    targets = {}
    for line in output.splitlines():
        path, _, target = line.partition("|")
        if target:
            targets[path] = Path(target).stem
    return targets


def _candidate_processes(name: str) -> set[str]:
    """Process names (normalized) that may belong to a program."""
    target = APPS[name]
    candidates = {_normalize(name)}  # "discord" -> Discord.exe
    if target.lower().endswith(".lnk"):
        # A shortcut: the .exe it points to ("Visual Studio Code" -> Code.exe)
        exe = _shortcut_targets().get(target)
        if exe:
            candidates.add(_normalize(exe))
    elif not target.lower().endswith(".url"):
        # A command or protocol: "chrome" -> chrome.exe, "steam://open/main" -> steam.exe
        known = KNOWN_PROCESSES.get(target.lower())
        base = known or target.split(":")[0]
        candidates.add(_normalize(base))
    return candidates - PROTECTED


def _find_processes(name: str) -> list[psutil.Process]:
    """Processes open right now that belong to the program."""
    candidates = _candidate_processes(name)
    own = {os.getpid(), os.getppid()}  # never Echo itself
    found = []
    for process in psutil.process_iter(["name"]):
        process_name = _normalize(Path(process.info["name"] or "").stem)
        if process_name in candidates and process.pid not in own:
            found.append(process)
    return found


def _taskkill(processes: list[psutil.Process], force: bool) -> list[psutil.Process]:
    """Asks Windows to close the processes and returns the ones still open.

    Without /F it's like pressing the X: the program may ask whether to save.
    With /F it closes at once and anything unsaved is lost.
    """
    for exe in {p.info["name"] for p in processes}:
        command = ["taskkill", "/IM", exe, "/T"] + (["/F"] if force else [])
        subprocess.run(command, capture_output=True, check=False)
    # Wait a little and check whether it really closed.
    _, still_open = psutil.wait_procs(processes, timeout=CLOSE_WAIT)
    return still_open


@tool
def close_app(name: str) -> str:
    """Closes an open program. Available programs: {closable_apps}. If it doesn't close, the tool itself asks the user whether to force it.

    Args:
        name: The program's name as it appears in the list of available ones.
    """
    key = name.strip().lower()
    if key not in APPS or key in NOT_CLOSABLE:
        return t("close.unknown", name=name)

    processes = _find_processes(key)
    if not processes:
        return t("close.not_open", name=name)

    # 1st nicely, without asking.
    still_open = _taskkill(processes, force=False)
    if not still_open:
        return t("close.closed", name=name)

    # It didn't close (it's asking whether to save, or it hid next to the
    # clock). Forcing only if the user says yes.
    if not ask_user(t("close.force_question", name=name)):
        return t("close.not_forced", name=name)
    if _taskkill(still_open, force=True):
        return t("close.failed", name=name)
    return t("close.forced", name=name)


# Like in open_app: the model needs to see the list of names.
DESCRIPTION_VALUES["closable_apps"] = ", ".join(
    n for n in APPS if n not in NOT_CLOSABLE
)
