"""Atajos para editar lo que escribo, como en cualquier programa de Windows.

prompt_toolkit trae atajos al estilo de Emacs (Ctrl+A = principio de línea,
Ctrl+Z = escribir un carácter raro...). Aquí se cambian por los de siempre:

- →            acepta la sugerencia en gris palabra a palabra
- Ctrl+→       acepta la sugerencia entera (sin sugerencia: salta a la
               siguiente palabra). Ctrl+← salta a la palabra anterior.
- Ctrl+Retroceso / Ctrl+Supr   borran una palabra hacia atrás / delante
- Shift+flechas (y Ctrl+Shift+flechas) seleccionan: eso ya lo trae prompt_toolkit
- Ctrl+A selecciona todo; Ctrl+C / Ctrl+X / Ctrl+V copian, cortan y pegan
  con el portapapeles de Windows
- Ctrl+Z deshace y Ctrl+Y rehace
"""

import re

from prompt_toolkit.application import get_app
from prompt_toolkit.filters import Condition, has_selection
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.selection import SelectionType

from echo.tools import portapapeles


@Condition
def _hay_sugerencia() -> bool:
    """¿Hay una sugerencia en gris y estoy al final de la línea?"""
    buffer = get_app().current_buffer
    return bool(
        buffer.suggestion
        and buffer.suggestion.text
        and buffer.document.is_cursor_at_the_end
    )


def _es_ctrl_retroceso(evento) -> bool:
    """¿Ha sido Ctrl+Retroceso o solo Retroceso?

    Las dos llegan como la misma tecla ("c-h") y solo cambia el carácter:
    \\x7f o \\x08. Pero cuál es cuál depende de cómo lee el teclado prompt_toolkit:
    en Windows Terminal (modo VT100) Retroceso = \\x7f y Ctrl+Retroceso = \\x08;
    en la consola clásica, al revés.
    """
    caracter = evento.key_sequence[0].data
    lector = getattr(evento.app.input, "console_input_reader", None)
    consola_clasica = type(lector).__name__ == "ConsoleInputReader"
    return caracter == ("\x7f" if consola_clasica else "\x08")


def teclas_de_edicion() -> KeyBindings:
    teclas = KeyBindings()

    # ------------------------------------------------ la sugerencia en gris

    @teclas.add("right", filter=_hay_sugerencia)
    def _(evento):
        # Solo la siguiente palabra, con el espacio que lleva delante (la
        # sugerencia de "abre" es " spotify y pon música") o la "/" de detrás.
        buffer = evento.current_buffer
        palabra = re.match(r"\s*[^\s/]*/?", buffer.suggestion.text).group()
        buffer.insert_text(palabra or buffer.suggestion.text)

    @teclas.add("c-right", filter=_hay_sugerencia)
    def _(evento):
        buffer = evento.current_buffer
        buffer.insert_text(buffer.suggestion.text)

    # ------------------------------------------------ moverse y borrar por palabras

    @teclas.add("c-right", filter=~_hay_sugerencia)
    def _(evento):
        # Como en Windows: al principio de la siguiente palabra (prompt_toolkit
        # iba al final de la palabra actual).
        buffer = evento.current_buffer
        buffer.exit_selection()
        salto = buffer.document.find_next_word_beginning()
        buffer.cursor_position += salto or len(buffer.document.text_after_cursor)

    @teclas.add("c-left")
    def _(evento):
        buffer = evento.current_buffer
        buffer.exit_selection()
        buffer.cursor_position += buffer.document.find_previous_word_beginning() or 0

    @teclas.add("c-h")  # Retroceso y Ctrl+Retroceso (ver _es_ctrl_retroceso)
    def _(evento):
        buffer = evento.current_buffer
        if buffer.selection_state:  # con algo seleccionado: se borra eso
            buffer.cut_selection()
        elif _es_ctrl_retroceso(evento):
            inicio = buffer.document.find_previous_word_beginning() or 0
            buffer.delete_before_cursor(-inicio)
        else:
            buffer.delete_before_cursor(1)

    @teclas.add("c-w")  # la terminal de VS Code manda Ctrl+W con Ctrl+Retroceso
    def _(evento):
        buffer = evento.current_buffer
        inicio = buffer.document.find_previous_word_beginning() or 0
        buffer.delete_before_cursor(-inicio)

    @teclas.add("c-delete")
    def _(evento):
        buffer = evento.current_buffer
        if buffer.selection_state:
            buffer.cut_selection()
            return
        fin = buffer.document.find_next_word_beginning() or len(
            buffer.document.text_after_cursor
        )
        buffer.delete(fin)

    # ------------------------------------------------ seleccionar, copiar y pegar

    @teclas.add("c-a")
    def _(evento):
        buffer = evento.current_buffer
        buffer.cursor_position = 0
        buffer.start_selection(SelectionType.CHARACTERS)
        buffer.selection_state.enter_shift_mode()  # escribir sustituye lo marcado
        buffer.cursor_position = len(buffer.text)

    # Ctrl+C sin selección sigue siendo "cortar la respuesta / borrar la línea"
    # (está en consola.py); con algo seleccionado, copia.
    @teclas.add("c-c", filter=has_selection)
    def _(evento):
        buffer = evento.current_buffer
        _copiar(buffer.copy_selection().text)
        buffer.exit_selection()

    @teclas.add("c-x", filter=has_selection, eager=True)
    def _(evento):
        _copiar(evento.current_buffer.cut_selection().text)

    @teclas.add(
        "c-v"
    )  # en Windows Terminal pega la propia terminal; esto es por si acaso
    def _(evento):
        buffer = evento.current_buffer
        if buffer.selection_state:
            buffer.cut_selection()
        try:
            texto = portapapeles.leer()
        except portapapeles.ErrorPortapapeles:
            return
        # Una sola línea: Intro enviaría el mensaje.
        buffer.insert_text(" ".join(texto.split("\n")).replace("\r", ""))

    # ------------------------------------------------ deshacer

    # save_before=False: por defecto, antes de cada atajo prompt_toolkit guarda
    # un punto de deshacer, y eso vacía la lista de "rehacer".
    @teclas.add("c-z", save_before=lambda _evento: False)
    def _(evento):
        evento.current_buffer.undo()

    @teclas.add("c-y", save_before=lambda _evento: False)
    def _(evento):
        evento.current_buffer.redo()

    return teclas


def _copiar(texto: str) -> None:
    if texto:
        try:
            portapapeles.copiar(texto)
        except portapapeles.ErrorPortapapeles:
            pass  # si otro programa lo tiene bloqueado, no pasa nada grave
