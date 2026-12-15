"""Opening a file or a folder with its usual program (the PDF in the PDF
reader, the folder in the Explorer...).

Safety: opening a file with Windows' default program can RUN it (.py, .bat,
.exe, .lnk, documents with macros...). That's why only folders and the types
on this allow list are opened, and only inside the folders Echo can read (the
same rules as read_file).
"""

import os
import subprocess
import sys
from pathlib import Path

from echo.language import t
from echo.tools import tool
from echo.tools.files import resolve, show

# The only things opened: documents, images, audio and video. Nothing that runs
# or that can carry macros (.docm, .xlsm...).
OPENABLE_EXTENSIONS = {
    # documents
    ".pdf",
    ".docx",
    ".doc",
    ".odt",
    ".rtf",
    ".xlsx",
    ".xls",
    ".ods",
    ".csv",
    ".pptx",
    ".ppt",
    ".odp",
    ".txt",
    ".md",
    # images
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".bmp",
    ".webp",
    ".svg",
    # audio and video
    ".mp3",
    ".wav",
    ".ogg",
    ".m4a",
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
}


def _open_with_system(path: Path) -> None:
    """The same as double-clicking the file or the folder."""
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


@tool
def open_file(file: str) -> str:
    """Opens a file or folder of the user in its program (PDF, Word, image, folder...) for them to see it. Use it only if they ask to open it; to know what it says, use read_file.

    Args:
        file: A path like "Desktop/notes/topic1.pdf" or some words from its name.
    """
    # First as a file; if not, as a folder ("open the Big Data folder").
    path = resolve(file)
    if isinstance(path, str):
        folder = resolve(file, folder=True)
        if isinstance(folder, Path):
            path = folder
    if isinstance(path, str):
        return path  # the problem (doesn't exist, several, no permission...)

    if path.is_file() and path.suffix.lower() not in OPENABLE_EXTENSIONS:
        return t(
            "open_file.refused", extension=path.suffix or t("open_file.no_extension")
        )
    try:
        _open_with_system(path)
    except OSError as error:
        return t("open_file.failed", file=show(path), error=error)
    if path.is_dir():
        return t("open_file.folder_opened", file=show(path))
    return t("open_file.opened", file=show(path))
