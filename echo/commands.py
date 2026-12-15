"""Echo's own commands: whatever the user types starting with "/".

Unlike tools, commands do NOT go through the model: the code runs them
directly, so they are instant and always exact.

How to add a command: a function with the @command decorator, which receives
the Context (console, brain and settings) and the text after the command
("/theme green" -> "green"). If it returns True, Echo closes.
Its description goes in echo/texts/ as "command.<name>" (and, if it takes an
argument, how to write it as "command.<name>.usage"), in every language.
"""

import difflib
from collections.abc import Callable
from dataclasses import dataclass, field

from prompt_toolkit.completion import Completer, Completion
from rich.box import ROUNDED
from rich.markup import escape
from rich.table import Table

from echo import language
from echo.console import THEMES, shortcuts
from echo.dates import strip_accents
from echo.language import language_name, t


@dataclass
class Context:
    """What the commands need to work."""

    console: object  # echo.console.Console
    brain: object  # echo.brain.Cerebro
    config: dict
    # The saved conversation that is open (/save, /load), if any, and how many
    # messages it had when saved: if there are more, something is unsaved.
    conversation: str | None = None
    title: str = ""
    saved: int = 0


@dataclass
class Command:
    name: str  # with the slash: "/help"
    function: Callable[[Context, str], bool | None]
    # To autocomplete the argument: a list, or a function that returns it
    # (e.g. the titles of the notes, which change).
    options: list[str] | Callable[[], list[str]] = field(default_factory=list)

    @property
    def description(self) -> str:
        """In the current language (it can change while Echo is open)."""
        return t(f"command.{self.name[1:]}")

    @property
    def usage(self) -> str:
        """How to write the argument, e.g. "[name]" ("" if it takes none)."""
        key = f"command.{self.name[1:]}.usage"
        return t(key) if language.has(key) else ""


# Every registered command: "/help" -> Command
COMMANDS: dict[str, Command] = {}


def command(name: str, options=None):
    """Decorator that registers a function as an Echo command."""

    def register(function):
        COMMANDS[name] = Command(name, function, options or [])
        return function

    return register


# Commands had Spanish names up to v0.3.0. If the user types an old one (e.g.
# from the history with ↑), Echo tells them the new name.
OLD_NAMES = {
    "/ayuda": "/help",
    "/olvidar": "/forget",
    "/limpiar": "/clear",
    "/herramientas": "/tools",
    "/modelo": "/model",
    "/tema": "/theme",
    "/salir": "/exit",
    "/agenda": "/calendar",
    "/recordatorios": "/reminders",
    "/notas": "/notes",
    "/tiempo": "/weather",
}

# Other names that work the same, without a notice (for Spanish speakers).
ALIASES = {"/idioma": "/language"}


def run_command(text: str, context: Context) -> bool:
    """Runs "/command arguments". Returns True if Echo has to close."""
    name, _, argument = text.strip().partition(" ")
    name = ALIASES.get(name.lower(), name.lower())
    if name in OLD_NAMES:
        # A command from when they were in Spanish: say so and run it anyway.
        new = OLD_NAMES[name]
        context.console.info(t("command.renamed", old=name, new=new))
        name = new
    cmd = COMMANDS.get(name)
    if cmd is None:
        # Left halfway ("/cal")? Every command starting like that. If not, a
        # typo? The closest one.
        similar = [c for c in COMMANDS if c.startswith(name)] or (
            difflib.get_close_matches(name, COMMANDS, n=1)
        )
        context.console.error(t("command.unknown", name=name))
        if similar:
            options = t("command.or").join(f"[accent]{c}[/]" for c in similar)
            context.console.info(t("command.did_you_mean", options=options))
        context.console.info(t("command.see_help"))
        return False
    return bool(cmd.function(context, argument.strip()))


class CommandCompleter(Completer):
    """Tab autocompletion: command names and, after them, their options."""

    def get_completions(self, document, _event):
        text = document.text_before_cursor
        if not text.startswith("/"):
            return  # normal text for the model: nothing to complete
        if " " not in text:
            # Complete the command name, with its description next to it.
            for cmd in COMMANDS.values():
                if cmd.name.startswith(text.lower()):
                    yield Completion(
                        cmd.name,
                        start_position=-len(text),
                        display_meta=cmd.description,
                    )
            return
        # Complete the argument ("/theme v" -> "violet").
        name, _, argument = text.partition(" ")
        cmd = COMMANDS.get(name.lower())
        if cmd:
            options = cmd.options() if callable(cmd.options) else cmd.options
            wanted = strip_accents(argument.lower())
            for option in options:
                # Ignoring accents and case: "proxima" finds "próxima".
                if strip_accents(option.lower()).startswith(wanted):
                    yield Completion(option, start_position=-len(argument))


def table(**options) -> Table:
    """A table with Echo's look (the commands use it)."""
    return Table(box=ROUNDED, border_style="muted", header_style="title", **options)


# ---------------------------------------------------------------- the commands


@command("/help")
def _help(ctx: Context, _argument: str) -> None:
    commands = table()
    commands.add_column(t("help.command"), style="accent", no_wrap=True)
    commands.add_column(t("help.what"), style="text")
    for cmd in COMMANDS.values():
        # escape: "[name]" would otherwise be read as a color tag and vanish.
        usage = f" [muted]{escape(cmd.usage)}[/]" if cmd.usage else ""
        commands.add_row(cmd.name + usage, cmd.description)
    ctx.console.show(commands)

    keys = table()
    keys.add_column(t("help.shortcut"), style="accent2", no_wrap=True)
    keys.add_column(t("help.what"), style="text")
    for key, use in shortcuts():
        keys.add_row(key, use[0].upper() + use[1:])
    ctx.console.show(keys)
    ctx.console.info(t("help.chat_hint"))


@command("/forget")
def _forget(ctx: Context, _argument: str) -> None:
    ctx.brain.olvidar()
    ctx.conversation, ctx.title, ctx.saved = None, "", 0
    ctx.console.success(t("forget.done"))


@command("/clear")
def _clear(ctx: Context, _argument: str) -> None:
    ctx.console.clear()


@command("/tools")
def _tools(ctx: Context, _argument: str) -> None:
    from echo.tools import HERRAMIENTAS

    tools = table()
    tools.add_column(t("tools.tool"), style="accent", no_wrap=True)
    tools.add_column(t("help.what"), style="text")
    tools.add_column(t("tools.confirms"), justify="center", style="warning")
    for name, function in HERRAMIENTAS.items():
        # Only the first sentence of the docstring.
        description = (function.__doc__ or "").strip().split(". ")[0].rstrip(".")
        confirms = "✓" if hasattr(function, "pregunta_confirmacion") else ""
        tools.add_row(name, description, confirms)
    ctx.console.show(tools)
    ctx.console.info(t("tools.count", count=len(HERRAMIENTAS)))


@command("/model")
def _model(ctx: Context, _argument: str) -> None:
    brain = ctx.brain
    info = table(show_header=False)
    info.add_column(style="accent")
    info.add_column(style="text")
    info.add_row(t("model.model"), brain.modelo)
    info.add_row(t("model.context"), t("model.tokens", count=brain.contexto))
    info.add_row(
        t("model.messages"),
        t("model.messages_value", count=len(brain.historial), max=brain.historial_max),
    )
    try:
        loaded = brain.cliente.ps().models
        mine = next((m for m in loaded if m.model == brain.modelo), None)
        if mine:
            gpu = mine.size_vram / mine.size * 100 if mine.size else 0
            state = t("model.loaded", size=mine.size / 1e9, gpu=gpu)
        else:
            state = t("model.unloaded")
    except Exception:  # noqa: BLE001 (if Ollama doesn't answer, just don't show the state)
        state = f"[error]{t('model.no_answer')}[/]"
    info.add_row(t("model.state"), state)
    ctx.console.show(info)


@command("/theme", options=list(THEMES))
def _theme(ctx: Context, argument: str) -> None:
    if not argument:
        for name, colors in THEMES.items():
            sample = " ".join(
                f"[{colors[c]}]██[/]"
                for c in ("accent", "accent2", "border", "warning")
            )
            current = (
                f" [muted]{t('theme.current')}[/]" if name == ctx.console.theme else ""
            )
            ctx.console.show(f"  {sample}  [text]{name}[/]{current}")
        ctx.console.info(t("theme.usage"))
        return
    if ctx.console.set_theme(argument.lower()):
        ctx.console.success(t("theme.applied", name=ctx.console.theme))
    else:
        ctx.console.error(t("theme.unknown", name=argument, options=", ".join(THEMES)))


@command("/language", options=["español", "english"])
def _language(ctx: Context, argument: str) -> None:
    if not argument:
        ctx.console.info(t("language.usage", language=language_name()))
        return
    code = language.parse_language(argument)
    if code is None:
        ctx.console.error(t("language.unknown"))
    elif code == language.current():
        ctx.console.info(t("language.already", language=language_name(code)))
    else:
        language.change(code)
        ctx.console.success(t("language.changed", language=language_name(code)))


# More commands in other files: importing them registers them with @command.
# It goes down here because those files use the decorator defined above, and
# before /exit so that /exit is the last one in /help and when pressing Tab.
from echo import (  # noqa: F401
    conversation_commands,
    direct_commands,
    document_commands,
    memory_commands,
)


@command("/exit")
def _exit(_ctx: Context, _argument: str) -> bool:
    return True
