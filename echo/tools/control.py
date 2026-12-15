"""Controlling Echo itself: shutting it down by asking ("apágate", "shut down").

The tool doesn't close the program at once: it only marks that it must exit.
main.py checks it after every answer, lets Echo finish saying goodbye and
exits cleanly, just like with /exit.
"""

import threading

from echo.language import t
from echo.tools import needs_confirmation, tool

# Set when the user has confirmed they want to shut Echo down.
# threading.Event is a thread-safe "switch".
shut_down = threading.Event()


@tool
@needs_confirmation(lambda: t("control.question"))
def shut_down_echo() -> str:
    """Shuts down and closes Echo, the assistant itself. Use it when the user says "shut down", "close Echo", "exit" or "turn off". Call it directly, without asking first: the tool itself asks the user for confirmation. It doesn't close other programs."""
    shut_down.set()
    return t("control.closing")
