"""Windows clipboard: reading what the user copied and copying text.

No extra libraries: Windows' API is used directly with ctypes.
- Reading: open the clipboard, ask for the text (CF_UNICODETEXT format) and close.
- Copying: reserve global memory, copy the text there and give it to the
  clipboard (from then on it's the clipboard's: Windows frees it).

Echo only looks at the clipboard when asked; it never watches it.
"""

import ctypes
import time
from ctypes import wintypes

from echo.language import t
from echo.tools import show_user, tool, user_request

CF_UNICODETEXT = 13  # Unicode text
GMEM_MOVEABLE = 0x0002

# At most this much text goes to the model (about 1700 tokens), like an attachment.
MAX_CHARACTERS = 6000
# On screen, at most these lines of what was copied.
MAX_LINES = 30

try:
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
except (AttributeError, OSError):  # not Windows
    _user32 = _kernel32 = None
else:
    # Tell ctypes what each function receives and returns. Without this, on
    # 64-bit Windows the "pointers" would be cut to 32 bits and it would fail.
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


class ClipboardError(Exception):
    """The clipboard couldn't be used."""


def _open() -> None:
    """Opens the clipboard. If another program has it open, it retries a little."""
    if _user32 is None:
        raise ClipboardError(t("clipboard.only_windows"))
    for _ in range(10):
        if _user32.OpenClipboard(None):
            return
        time.sleep(0.05)
    raise ClipboardError(t("clipboard.busy"))


def read() -> str:
    """The text copied right now ("" if what's copied isn't text)."""
    _open()
    try:
        if not _user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return ""  # an image, files...
        memory = _user32.GetClipboardData(CF_UNICODETEXT)
        if not memory:
            return ""
        pointer = _kernel32.GlobalLock(memory)
        try:
            return ctypes.wstring_at(pointer)
        finally:
            _kernel32.GlobalUnlock(memory)
    finally:
        _user32.CloseClipboard()


def copy(text: str) -> None:
    """Puts a text in the clipboard (as if the user had copied it)."""
    data = text.encode("utf-16-le") + b"\x00\x00"  # Windows text + end
    if _kernel32 is None:
        raise ClipboardError(t("clipboard.only_windows"))
    memory = _kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not memory:
        raise ClipboardError(t("clipboard.no_memory"))
    pointer = _kernel32.GlobalLock(memory)
    ctypes.memmove(pointer, data, len(data))
    _kernel32.GlobalUnlock(memory)

    _open()
    try:
        _user32.EmptyClipboard()
        if not _user32.SetClipboardData(CF_UNICODETEXT, memory):
            _kernel32.GlobalFree(memory)  # not accepted: it's ours, so it's freed
            raise ClipboardError(t("clipboard.refused"))
    finally:
        _user32.CloseClipboard()


@tool
def read_clipboard() -> str:
    """Reads the text the user copied (Ctrl+C). ALWAYS use it when they talk about "what I copied", "this I copied" or "the clipboard" (seeing it, summarising it, translating it, correcting it...): don't ask them to paste it."""
    try:
        text = read()
    except ClipboardError as error:
        return t("clipboard.cannot_read", error=error)
    if not text.strip():
        return t("clipboard.empty")

    short = text[:MAX_CHARACTERS]
    notice = ""
    if len(text) > MAX_CHARACTERS:
        notice = t("clipboard.only_start", shown=MAX_CHARACTERS, total=len(text)) + "\n"

    # What was read is always shown on screen, as it is, drawn by the code.
    # That way "what have I copied?" comes out literally even if the model gets
    # confused (it often summarised it instead of showing it), and with
    # "summarise it" the user sees the original.
    title = t("clipboard.title", count=len(text))
    if show_user(title, _trim_lines(short)):
        return f"{t('clipboard.copied_text')}:\n{notice}<<<\n{short}\n>>>\n" + t(
            "clipboard.after_shown", request=user_request()
        )
    # Without a screen (shouldn't happen in the chat): the model gives the text.
    # The instruction goes AFTER the text: the model pays more attention to what it reads last.
    return f"{t('clipboard.copied_text')}:\n{notice}<<<\n{short}\n>>>\n" + t(
        "clipboard.after_text"
    )


def _trim_lines(text: str) -> str:
    """For the screen: at most MAX_LINES, so as not to fill it with an article."""
    lines = text.splitlines()
    if len(lines) <= MAX_LINES:
        return text
    return (
        "\n".join(lines[:MAX_LINES])
        + "\n"
        + t("clipboard.more_lines", count=len(lines) - MAX_LINES)
    )


@tool
def copy_to_clipboard(text: str) -> str:
    """Copies a text to the clipboard (it replaces what the user had copied). Use it ONLY if they ask for it explicitly: "copy that", "copy it", "copy the summary". To translate, summarise or correct, answer in the chat and DON'T copy.

    Args:
        text: The exact text to copy.
    """
    if not (text or "").strip():
        return t("clipboard.nothing_to_copy")
    try:
        copy(text)
    except ClipboardError as error:
        return t("clipboard.cannot_copy", error=error)
    return t("clipboard.copied", count=len(text))
