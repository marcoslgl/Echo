"""Echo's entry point: the chat in the terminal.

Whatever starts with "/" is a command (the code runs it right away); the rest
goes to the brain, which answers and uses tools.
Run with:  python main.py
"""

import threading
import traceback
from contextlib import suppress

from ollama import ResponseError
from prompt_toolkit.completion import merge_completers

from echo import documents, language, memory, server
from echo.attachments import CompletadorArchivos, ErrorAdjunto, expandir
from echo.brain import Cerebro
from echo.commands import CommandCompleter, Context, run_command
from echo.config import LOGS, load_config
from echo.console import Console
from echo.dates import ahora
from echo.direct_commands import toca_resumen
from echo.language import t
from echo.notify import notificar
from echo.tools.calendar import iniciar_sincronizacion, resumen_proximo_evento
from echo.tools.control import apagar
from echo.tools.reminders import iniciar_avisos, resumen_pendientes
from echo.tools.system import fecha_de_hoy


def log_error(text: str) -> None:
    """Saves the full error in logs/errors.log (not tracked) to see what
    happened even after the window is gone."""
    file = LOGS / "errors.log"
    file.parent.mkdir(exist_ok=True)
    with file.open("a", encoding="utf-8") as f:
        f.write(f"\n=== {ahora():%Y-%m-%d %H:%M:%S} · while typing: {text}\n")
        f.write(traceback.format_exc())


def greeting(name: str) -> str:
    """'Good afternoon, Ana.' depending on the time of day."""
    hour = ahora().hour
    if 6 <= hour < 14:
        moment = t("main.good_morning")
    elif 14 <= hour < 21:
        moment = t("main.good_afternoon")
    else:
        moment = t("main.good_evening")
    return f"{moment}, {name}." if name else f"{moment}."


def main() -> None:
    config = load_config()
    model = config["brain"]["model"]

    # How Ollama is doing: "" (ready), loading, indexing or no Ollama (a text
    # key). The thread in prepare() changes it and the bar shows it.
    model_state = {"key": ""}

    # The bottom bar: model, pending reminders, next event and /help.
    def bar() -> str:
        state = f" ({t(model_state['key'])})" if model_state["key"] else ""
        return (
            f"{model}{state}  │  ⏰ {resumen_pendientes()}  │  "
            f"📅 {resumen_proximo_evento()}  │  /help"
        )

    # Tab completes commands (/...) and file paths (@...).
    completer = merge_completers([CommandCompleter(), CompletadorArchivos()])
    console = Console(config, completer=completer, bar=bar)
    # The first time: choose Spanish or English (stored in data/language.txt).
    if not language.chosen():
        console.choose_language()
    brain = Cerebro(
        config,
        al_usar_herramienta=console.using_tool,
        confirmar=console.confirm,
        mostrar=console.show_text,
        # What Echo remembers that is relevant (and saving "recuerda que...").
        notas=lambda text: memory.nota(text, brain.nombre, console.confirm),
    )
    context = Context(console, brain, config)

    def alert(text: str) -> None:
        """A reminder going off: in the console, with a sound and a Windows
        notification (in case the window is minimized)."""
        console.alert(text)
        notificar("Echo", text)

    # Background thread for reminders and timers. Started before the welcome
    # so the bar already knows how many there are.
    iniciar_avisos(alert)
    # If the calendar is connected to Google Calendar: sync it now and every few
    # minutes, in the background (without internet, the local copy is used).
    iniciar_sincronizacion()

    name = config.get("user", {}).get("name", "")
    console.welcome(model, greeting(name), f"{fecha_de_hoy()} · {resumen_pendientes()}")

    # If Ollama is closed, open it (and close it on exit). If it was already
    # open, own_ollama stays None and it's left alone.
    host = config["brain"]["host"]
    own_ollama = None
    if not server.abierto(host):
        own_ollama = server.abrir(host)
        if own_ollama:
            console.info(t("main.ollama_opened"))
        else:
            console.error(t("main.ollama_cant_open"))

    def prepare() -> None:
        """In the background, so the user can type meanwhile: wait for Ollama
        to start (if Echo opened it), load the model on the graphics card and
        update the documents index (only what's new or changed)."""
        model_state["key"] = "main.loading"
        if own_ollama and not server.esperar(host, own_ollama):
            model_state["key"] = "main.no_ollama"
            console.error(t("main.ollama_didnt_start"))
            return
        try:
            brain.precargar()
        except Exception:  # noqa: BLE001 (if it fails, it shows when asking; it doesn't bring Echo down)
            model_state["key"] = "main.no_ollama"
            return
        model_state["key"] = "main.indexing"
        # If it fails, no problem: it's tried again before every search.
        with suppress(Exception):
            documents.sincronizar()
        model_state["key"] = ""

    # daemon: closing Echo halfway through loading isn't held up by the thread.
    threading.Thread(target=prepare, daemon=True).start()

    # In the morning, the first time of the day: the daily summary (/morning).
    if toca_resumen(config):
        run_command("/morning", context)

    try:
        chat(console, brain, context)
    finally:
        # Free the graphics card right away, without waiting Ollama's 5 minutes,
        # and close Ollama if Echo opened it.
        brain.descargar()
        server.cerrar(own_ollama)
    console.info(t("main.goodbye"))


def chat(console: Console, brain: Cerebro, context: Context) -> None:
    """The chat loop: read what the user types and answer, until exiting."""
    while True:
        try:
            text = console.read()
        except (KeyboardInterrupt, EOFError):
            break  # Ctrl+C on an empty line or Ctrl+D: exit

        if not text:
            continue

        try:
            if text.startswith("/") or text.lower() in ("salir", "exit"):
                order = text if text.startswith("/") else "/exit"
                if run_command(order, context):
                    break
                continue

            # Files attached with @: they are read and pasted into the message.
            try:
                message, attachments = expandir(text)
            except ErrorAdjunto as error:
                console.error(str(error))
                console.info(t("main.attachment_not_sent"))
                continue
            for attachment in attachments:
                console.info(f"📎 {attachment}")

            # The answer arrives in pieces; it's joined and shown whole in a
            # panel, already formatted (markdown, tables...).
            with console.thinking():
                answer = "".join(brain.pensar(message))
            console.answer(answer)
        except ConnectionError:
            console.error(t("main.ollama_unreachable"))
        except ResponseError as error:
            console.error(t("main.ollama_error", error=error.error))
        except KeyboardInterrupt:
            console.info(t("main.interrupted"))
        except Exception as error:  # noqa: BLE001 (on purpose: a failure must not close Echo)
            # Any other failure: say so, save the details and carry on.
            log_error(text)
            console.error(t("main.failed", error=error))
            console.info(t("main.still_running"))

        # "Apágate" confirmed: exit after saying goodbye.
        if apagar.is_set():
            break


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 (on purpose: the window must not close without explaining)
        # Serious failure (e.g. when starting): show it and wait, because if
        # Echo was opened from the shortcut the window would close at once and
        # the error would never be seen.
        log_error("(at startup or outside the chat)")
        traceback.print_exc()
        input("\n" + t("main.crashed"))
