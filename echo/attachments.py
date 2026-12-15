"""Attaching files to the message with @: "resume @Escritorio/apuntes.txt".

- When typing @, Tab completes the path (only allowed folders and files).
- Names with spaces go in quotes: @"Escritorio/factura luz.docx".
- When sending, Echo reads each file and gives it to the model pasted into
  the message.
- An @ stuck to another word (juan@gmail.com) is not an attachment.

It uses the same safety rules as the file tools.
"""

import re

from prompt_toolkit.completion import Completer, Completion

from echo.dates import strip_accents
from echo.language import t
from echo.tools import files

# At most this much attached text per message (about 1700 tokens): more doesn't
# fit in the model's working memory together with everything else.
MAX_CHARACTERS = 6000


class AttachmentError(Exception):
    """An @attachment that can't be used (it doesn't exist, isn't allowed...)."""


# @"path with spaces" or @path_without_spaces, at the start or after a space.
# Trailing punctuation isn't part of the path: in "¿qué pone en @notas.md?" the
# file is "notas.md" (+? takes the least, and the lookahead checks that only
# punctuation and then a space or the end follow).
PATTERN = re.compile(r'(?:(?<=\s)|^)@(?:"([^"]+)"|([^\s"]+?)(?=[?!,;:.)]*(?:\s|$)))')


def expand(text: str) -> tuple[str, list[str]]:
    """Reads the message's attachments and pastes them at the end.

    Returns (message for the model, descriptions of the attachments).
    Raises AttachmentError with the explanation if a file can't be read.
    """
    references = [m.group(1) or m.group(2) for m in PATTERN.finditer(text)]
    if not references:
        return text, []

    paths = []
    for reference in references:
        path = files.resolver(reference)
        if isinstance(path, str):  # a text: the reason it can't be used
            raise AttachmentError(f"@{reference}: {path}")
        paths.append(path)

    per_file = MAX_CHARACTERS // len(paths)  # the room is shared
    blocks, descriptions = [], []
    for path in paths:
        name = files.mostrar(path)
        try:
            content = files.leer_texto(path)
        except ValueError as error:
            raise AttachmentError(f"@{name}: {error}.") from None
        except Exception as error:  # noqa: BLE001 (broken PDF...: said without closing Echo)
            raise AttachmentError(
                f"@{name}: {t('attach.damaged', error=error)}"
            ) from None
        if not content.strip():
            raise AttachmentError(f"@{name}: {t('attach.no_text')}")

        notice = ""
        if len(content) > per_file:
            part = per_file // files.CARACTERES_POR_PARTE + 1
            notice = "\n" + t(
                "attach.cut", shown=per_file, total=len(content), part=part
            )
            content = content[:per_file]
        blocks.append(
            f"--- {t('attach.start')}: {name} ---\n{content}{notice}\n"
            f"--- {t('attach.end')} {name} ---"
        )
        descriptions.append(
            f"{name} · {files.tamano(path.stat().st_size)}"
            + (f" · {t('attach.only_start')}" if notice else "")
        )

    # In the message, every @reference becomes the file's name.
    message = PATTERN.sub(lambda m: files.mostrar(paths.pop(0)), text)
    return message + "\n\n" + "\n\n".join(blocks), descriptions


def _normalize(text: str) -> str:
    return strip_accents(text.lower())


class FileCompleter(Completer):
    """Tab after @: the allowed folders and what's inside them."""

    def get_completions(self, document, _event):
        text = document.text_before_cursor
        # The last @ that starts a word, with or without quotes.
        found = re.search(r'(?:(?<=\s)|^)@("?)([^"@]*)$', text)
        if not found:
            return
        quotes, typed = found.groups()
        if not quotes and " " in typed:
            return  # without quotes, a space ends the path
        replace = len(quotes) + len(typed)  # what's after the @
        folder, _, prefix = typed.rpartition("/")

        if not folder:  # no folder yet: the allowed ones
            for label in files.PERMITIDAS:
                if _normalize(label).startswith(_normalize(prefix)):
                    yield Completion(
                        f"{label}/",
                        start_position=-replace,
                        display_meta=t("attach.folder"),
                    )
            return

        base = files.resolver(folder, carpeta_valida=True)
        if isinstance(base, str):
            return  # it doesn't exist or isn't allowed
        try:
            entries = sorted(
                base.iterdir(), key=lambda e: (e.is_file(), e.name.lower())
            )
        except OSError:
            return
        for entry in entries[:300]:
            if entry.name.startswith(".") or not files.permitido(entry):
                continue
            if not _normalize(entry.name).startswith(_normalize(prefix)):
                continue
            is_folder = entry.is_dir()
            path = f"{folder}/{entry.name}" + ("/" if is_folder else "")
            if " " in path or quotes:
                # With spaces, in quotes. A folder's are left open, to keep
                # completing inside it.
                insert = f'"{path}' + ("" if is_folder else '"')
            else:
                insert = path
            yield Completion(
                insert,
                start_position=-replace,
                display=entry.name + ("/" if is_folder else ""),
                display_meta=t("attach.folder")
                if is_folder
                else files.tamano(entry.stat().st_size),
            )
