"""Shortcuts for editing what the user types, like in any Windows program.

prompt_toolkit comes with Emacs-style shortcuts (Ctrl+A = start of line,
Ctrl+Z = type an odd character...). Here they become the usual ones:

- →            accepts the grey suggestion word by word
- Ctrl+→       accepts the whole suggestion (without one: jumps to the next
               word). Ctrl+← jumps to the previous word.
- Ctrl+Backspace / Ctrl+Delete   delete a word backwards / forwards
- Shift+arrows (and Ctrl+Shift+arrows) select: prompt_toolkit already does it
- Ctrl+A selects everything; Ctrl+C / Ctrl+X / Ctrl+V copy, cut and paste
  with the Windows clipboard
- Ctrl+Z undoes and Ctrl+Y redoes
"""

import re

from prompt_toolkit.application import get_app
from prompt_toolkit.filters import Condition, has_selection
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.selection import SelectionType

from echo.tools import clipboard


@Condition
def _has_suggestion() -> bool:
    """Is there a grey suggestion, with the cursor at the end of the line?"""
    buffer = get_app().current_buffer
    return bool(
        buffer.suggestion
        and buffer.suggestion.text
        and buffer.document.is_cursor_at_the_end
    )


def _is_ctrl_backspace(event) -> bool:
    """Was it Ctrl+Backspace or just Backspace?

    Both arrive as the same key ("c-h") and only the character changes: \\x7f
    or \\x08. Which is which depends on how prompt_toolkit reads the keyboard:
    in Windows Terminal (VT100 mode) Backspace = \\x7f and Ctrl+Backspace =
    \\x08; in the classic console, the other way round.
    """
    char = event.key_sequence[0].data
    reader = getattr(event.app.input, "console_input_reader", None)
    classic_console = type(reader).__name__ == "ConsoleInputReader"
    return char == ("\x7f" if classic_console else "\x08")


def editing_keys() -> KeyBindings:
    keys = KeyBindings()

    # ------------------------------------------------ the grey suggestion

    @keys.add("right", filter=_has_suggestion)
    def _(event):
        # Only the next word, with the space before it (the suggestion for
        # "abre" is " spotify y pon música") or the "/" after it.
        buffer = event.current_buffer
        word = re.match(r"\s*[^\s/]*/?", buffer.suggestion.text).group()
        buffer.insert_text(word or buffer.suggestion.text)

    @keys.add("c-right", filter=_has_suggestion)
    def _(event):
        buffer = event.current_buffer
        buffer.insert_text(buffer.suggestion.text)

    # ------------------------------------------------ moving and deleting by words

    @keys.add("c-right", filter=~_has_suggestion)
    def _(event):
        # Like in Windows: to the start of the next word (prompt_toolkit went to
        # the end of the current one).
        buffer = event.current_buffer
        buffer.exit_selection()
        jump = buffer.document.find_next_word_beginning()
        buffer.cursor_position += jump or len(buffer.document.text_after_cursor)

    @keys.add("c-left")
    def _(event):
        buffer = event.current_buffer
        buffer.exit_selection()
        buffer.cursor_position += buffer.document.find_previous_word_beginning() or 0

    @keys.add("c-h")  # Backspace and Ctrl+Backspace (see _is_ctrl_backspace)
    def _(event):
        buffer = event.current_buffer
        if buffer.selection_state:  # with something selected: delete that
            buffer.cut_selection()
        elif _is_ctrl_backspace(event):
            start = buffer.document.find_previous_word_beginning() or 0
            buffer.delete_before_cursor(-start)
        else:
            buffer.delete_before_cursor(1)

    @keys.add("c-w")  # VS Code's terminal sends Ctrl+W for Ctrl+Backspace
    def _(event):
        buffer = event.current_buffer
        start = buffer.document.find_previous_word_beginning() or 0
        buffer.delete_before_cursor(-start)

    @keys.add("c-delete")
    def _(event):
        buffer = event.current_buffer
        if buffer.selection_state:
            buffer.cut_selection()
            return
        end = buffer.document.find_next_word_beginning() or len(
            buffer.document.text_after_cursor
        )
        buffer.delete(end)

    # ------------------------------------------------ select, copy and paste

    @keys.add("c-a")
    def _(event):
        buffer = event.current_buffer
        buffer.cursor_position = 0
        buffer.start_selection(SelectionType.CHARACTERS)
        buffer.selection_state.enter_shift_mode()  # typing replaces the selection
        buffer.cursor_position = len(buffer.text)

    # Ctrl+C without a selection is still "stop the answer / clear the line"
    # (in console.py); with something selected, it copies.
    @keys.add("c-c", filter=has_selection)
    def _(event):
        buffer = event.current_buffer
        _copy(buffer.copy_selection().text)
        buffer.exit_selection()

    @keys.add("c-x", filter=has_selection, eager=True)
    def _(event):
        _copy(event.current_buffer.cut_selection().text)

    # In Windows Terminal the terminal itself pastes; this is just in case.
    @keys.add("c-v")
    def _(event):
        buffer = event.current_buffer
        if buffer.selection_state:
            buffer.cut_selection()
        try:
            text = clipboard.leer()
        except clipboard.ErrorPortapapeles:
            return
        # A single line: Enter would send the message.
        buffer.insert_text(" ".join(text.split("\n")).replace("\r", ""))

    # ------------------------------------------------ undo

    # save_before=False: by default prompt_toolkit saves an undo point before
    # every shortcut, and that empties the "redo" list.
    @keys.add("c-z", save_before=lambda _event: False)
    def _(event):
        event.current_buffer.undo()

    @keys.add("c-y", save_before=lambda _event: False)
    def _(event):
        event.current_buffer.redo()

    return keys


def _copy(text: str) -> None:
    if text:
        try:
            clipboard.copiar(text)
        except clipboard.ErrorPortapapeles:
            pass  # if another program has it locked, nothing serious happens
