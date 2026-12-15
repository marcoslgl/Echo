"""Echo's console: everything shown in the terminal.

Built on two libraries:
- rich: colors, panels, tables and markdown.
- prompt_toolkit: the input line, with autocompletion (Tab), history (up/down
  arrows, kept between sessions) and a status bar at the bottom.

The rest of Echo never calls print(): it asks the console to show things, so
the look is changed here without touching anything else.
"""

from collections.abc import Callable
from contextlib import contextmanager

from prompt_toolkit import PromptSession
from prompt_toolkit import prompt as ask
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer
from prompt_toolkit.filters import has_completions
from prompt_toolkit.history import FileHistory
from prompt_toolkit.key_binding import KeyBindings, merge_key_bindings
from prompt_toolkit.patch_stdout import patch_stdout
from prompt_toolkit.styles import Style
from rich.box import ROUNDED
from rich.console import Console as RichConsole
from rich.console import Group
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

from echo import language
from echo.config import DATA
from echo.keys import editing_keys
from echo.language import t

# Answers that count as "yes" in a confirmation, in both languages (in English
# "sí" also works, and the other way round: nobody says no by accident).
YES_ANSWERS = ("s", "si", "sí", "vale", "ok", "claro", "y", "yes", "yeah", "sure")

HISTORY_FILE = DATA / "console_history.txt"

# ---------------------------------------------------------------- color themes
# Each theme is a palette of hex colors (#rrggbb). accent and accent2 also make
# the logo's gradient.
THEMES = {
    # Violet and pink (Catppuccin Mocha palette)
    "violet": {
        "accent": "#cba6f7",
        "accent2": "#f5c2e7",
        "text": "#cdd6f4",
        "muted": "#7f849c",
        "border": "#b4befe",
        "bar": "#313244",
        "success": "#a6e3a1",
        "warning": "#f9e2af",
        "error": "#f38ba8",
    },
    # Cyan and amber, like Jarvis's HUD
    "cyan": {
        "accent": "#22d3ee",
        "accent2": "#fbbf24",
        "text": "#e0f2fe",
        "muted": "#64748b",
        "border": "#38bdf8",
        "bar": "#0f172a",
        "success": "#4ade80",
        "warning": "#fbbf24",
        "error": "#f87171",
    },
    # Phosphor green of an old terminal
    "green": {
        "accent": "#4ade80",
        "accent2": "#a3e635",
        "text": "#d1fae5",
        "muted": "#6b7280",
        "border": "#22c55e",
        "bar": "#052e16",
        "success": "#86efac",
        "warning": "#fde047",
        "error": "#f87171",
    },
    # Greys with a single blue accent
    "plain": {
        "accent": "#60a5fa",
        "accent2": "#93c5fd",
        "text": "#e5e7eb",
        "muted": "#6b7280",
        "border": "#4b5563",
        "bar": "#1f2937",
        "success": "#86efac",
        "warning": "#fcd34d",
        "error": "#fca5a5",
    },
}
# Theme names up to v0.7 (still valid in config.local.yaml and /theme).
OLD_THEMES = {"violeta": "violet", "cian": "cyan", "verde": "green", "sobrio": "plain"}

LOGO = """\
███████╗ ██████╗██╗  ██╗ ██████╗
██╔════╝██╔════╝██║  ██║██╔═══██╗
█████╗  ██║     ███████║██║   ██║
██╔══╝  ██║     ██╔══██║██║   ██║
███████╗╚██████╗██║  ██║╚██████╔╝
╚══════╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝"""


def shortcuts() -> list[tuple[str, str]]:
    """Keyboard shortcuts (key, what it does), shown on welcome and in /help."""
    return [
        ("Ctrl+Alt+Shift+E", t("shortcut.open_echo")),
        ("Tab", t("shortcut.tab")),
        ("@ + Tab", t("shortcut.attach")),
        ("↑ / ↓", t("shortcut.history")),
        ("→ / Ctrl+→", t("shortcut.suggestion")),
        ("Ctrl+← / Ctrl+→", t("shortcut.words")),
        (f"Ctrl+{t('key.backspace')}", t("shortcut.delete_word")),
        ("Ctrl+A · Ctrl+Z", t("shortcut.select_undo")),
        ("Ctrl+C", t("shortcut.cancel")),
        (f"Ctrl+C ({t('key.empty')})", t("shortcut.exit")),
    ]


def _gradient(color1: str, color2: str, steps: int) -> list[str]:
    """Colors in between two hex colors (for the logo)."""
    a = [int(color1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(color2[i : i + 2], 16) for i in (1, 3, 5)]
    colors = []
    for step in range(steps):
        f = step / max(steps - 1, 1)
        rgb = [round(x + (y - x) * f) for x, y in zip(a, b, strict=True)]
        colors.append("#" + "".join(f"{c:02x}" for c in rgb))
    return colors


class Console:
    """Shows things in the terminal and reads what the user types."""

    def __init__(
        self,
        config: dict,
        completer: Completer | None = None,
        bar: Callable[[], str] | None = None,
    ):
        settings = config.get("console", {})
        self.show_tools = config.get("show_tools", False)
        self.rich = RichConsole(highlight=False)  # highlight: don't color loose numbers
        self._bar = bar
        self._status = None  # the "thinking…" animation while it's running

        HISTORY_FILE.parent.mkdir(exist_ok=True)
        self.session = PromptSession(
            history=FileHistory(str(HISTORY_FILE)),  # up/down between sessions
            auto_suggest=AutoSuggestFromHistory(),  # grey suggestion; → accepts it
            completer=completer,
            complete_while_typing=True,  # the menu opens by itself when typing "/"
            # The editing keys go last: when they clash, they win (e.g. Ctrl+C
            # with selected text copies instead of clearing the line).
            key_bindings=merge_key_bindings([self._keys(), editing_keys()]),
            bottom_toolbar=self._bar_text if bar else None,
            refresh_interval=5,  # refresh the bar (reminders) every 5 s
        )
        self.set_theme(settings.get("theme", "violet"))

    # ------------------------------------------------------------ theme

    def set_theme(self, name: str) -> bool:
        """Applies a theme from THEMES. False if it doesn't exist."""
        name = OLD_THEMES.get(name, name)
        if name not in THEMES:
            return False
        self.theme = name
        c = self.colors = THEMES[name]
        # Named styles for rich, used as "[accent]text[/]". They can't be
        # combined outside the brackets ("bold accent" fails in header_style=...),
        # which is why "title" already includes the bold.
        self.rich.push_theme(
            Theme(
                {
                    "accent": c["accent"],
                    "accent2": c["accent2"],
                    "title": f"bold {c['accent']}",
                    "key": f"bold {c['accent2']}",
                    "text": c["text"],
                    "muted": c["muted"],
                    "success": c["success"],
                    "warning": c["warning"],
                    "error": c["error"],
                    # Colors of the answers' markdown
                    "markdown.h1": f"bold {c['accent']}",
                    "markdown.h2": f"bold {c['accent']}",
                    "markdown.h3": f"bold {c['accent2']}",
                    "markdown.strong": f"bold {c['accent2']}",
                    "markdown.code": c["warning"],
                    "markdown.item.bullet": c["accent"],
                    "markdown.item.number": c["accent"],
                    "markdown.link": c["border"],
                }
            )
        )
        # Styles for prompt_toolkit: the input line, the menu and the bar.
        self.session.style = Style.from_dict(
            {
                "symbol": f"{c['accent']} bold",
                "": c["text"],
                "auto-suggestion": c["muted"],
                "completion-menu.completion": f"bg:{c['bar']} {c['text']}",
                "completion-menu.completion.current": f"bg:{c['accent']} #11111b bold",
                "completion-menu.meta.completion": f"bg:{c['bar']} {c['muted']}",
                "completion-menu.meta.completion.current": f"bg:{c['accent2']} #11111b",
                "bottom-toolbar": f"noreverse bg:{c['bar']} {c['muted']}",
                "bottom-toolbar.accent": f"bg:{c['bar']} {c['accent']} bold",
            }
        )
        return True

    # ------------------------------------------------------------ input

    def _keys(self) -> KeyBindings:
        """Shortcuts of the input line."""
        keys = KeyBindings()

        @keys.add("c-c")
        def _(event):
            # Ctrl+C with text typed: clears the line. With an empty line: exit.
            buffer = event.app.current_buffer
            if buffer.text:
                buffer.reset()
            else:
                event.app.exit(exception=KeyboardInterrupt)

        # With the suggestions menu open, the arrows move through it (prompt_toolkit
        # does that) and Tab ACCEPTS the highlighted option instead of moving to the
        # next one. Without the menu, Tab works as usual (it opens it).
        @keys.add("tab", filter=has_completions)
        def _(event):
            buffer = event.app.current_buffer
            state = buffer.complete_state
            chosen = state.current_completion or state.completions[0]
            buffer.apply_completion(chosen)
            # A folder ("Escritorio/"): open the menu again with what's inside,
            # to keep building the path.
            if chosen.text.endswith("/"):
                buffer.start_completion(select_first=False)

        return keys

    def _bar_text(self):
        """Bottom bar: whatever the 'bar' function returns."""
        return [("class:bottom-toolbar.accent", " ◆ "), ("", self._bar() + " ")]

    def read(self) -> str:
        """Waits for the user to type something and returns it (stripped).

        Raises KeyboardInterrupt (Ctrl+C on an empty line) or EOFError (Ctrl+D).
        """
        self.rich.print()
        # patch_stdout: a reminder that pops up while typing is shown above
        # without erasing what's typed. raw=True lets the colors through.
        with patch_stdout(raw=True):
            text = self.session.prompt([("class:symbol", "❯ ")])
        return text.strip()

    def confirm(self, question: str) -> bool:
        """Asks yes or no before a dangerous action."""
        # Stop the "thinking…" animation, if it's running, so the user can type.
        if self._status:
            self._status.stop()
        try:
            self.rich.print(
                f"[warning]?[/] [bold text]{question}[/] [muted]{t('confirm.yes_no')}[/]"
            )
            # An empty Enter (e.g. one pressed by mistake) isn't an answer: ask
            # again. Nothing is done until the answer is yes.
            answer = ""
            while not answer.strip():
                answer = ask([("class:symbol", "  ❯ ")], style=self.session.style)
        except (KeyboardInterrupt, EOFError):
            answer = ""  # when in doubt, no
        finally:
            if self._status:
                self._status.start()
        yes = answer.strip().lower() in YES_ANSWERS
        self.rich.print(
            f"  [success]✓ {t('confirm.yes')}[/]"
            if yes
            else f"  [error]✗ {t('confirm.no')}[/]"
        )
        return yes

    def choose_language(self) -> None:
        """The first time Echo starts: choose Spanish or English.

        Asks until the answer is understood (1, 2, "español", "english"...).
        With Ctrl+C Spanish stays, without saving it: Echo asks again next time.
        """
        self.rich.print()
        self.rich.print(f"[title]{t('language.choose')}[/]")
        for number, name in enumerate(language.LANGUAGES.values(), 1):
            self.rich.print(f"  [key]{number}[/] {name}")
        code = None
        try:
            while code is None:
                code = language.parse_language(
                    ask([("class:symbol", "  ❯ ")], style=self.session.style)
                )
        except (KeyboardInterrupt, EOFError):
            return
        language.change(code)
        self.rich.print(f"  [success]✓ {language.LANGUAGES[code]}[/]")

    # ------------------------------------------------------------ output

    def welcome(self, model: str, greeting: str, details: str) -> None:
        """The logo with a gradient and a greeting, inside a panel."""
        lines = LOGO.splitlines()
        colors = _gradient(self.colors["accent"], self.colors["accent2"], len(lines))
        logo = Text()
        for line, color in zip(lines, colors, strict=True):
            logo.append(line + "\n", style=f"bold {color}")
        # Shortcuts as "key  what it does": two columns if the window is wide,
        # one if it's narrow (so the sentences don't wrap).
        per_row = 2 if self.rich.width >= 120 else 1
        table = Table.grid(padding=(0, 2))
        for _ in range(per_row):
            table.add_column(style="key", no_wrap=True)
            table.add_column(style="muted", no_wrap=True)
        keys = shortcuts()
        for i in range(0, len(keys), per_row):
            row = []
            for key, use in keys[i : i + per_row]:
                row += [key, use]
            table.add_row(*row)

        content = Group(
            logo,
            Text.from_markup(f"[bold text]{greeting}[/]"),
            Text.from_markup(f"[muted]{details}[/]"),
            Text(),
            table,
            Text(),
            Text.from_markup(f"[muted]{t('console.help_hint')}[/]"),
        )
        self.rich.print(
            Panel(
                content,
                box=ROUNDED,
                border_style=self.colors["border"],
                subtitle=f"[muted]{model}[/]",
                subtitle_align="right",
                padding=(1, 3),
            )
        )

    @contextmanager
    def thinking(self, text: str = ""):
        """An animation with a text ("thinking…") while something takes time."""
        self._status = self.rich.status(
            f"[muted]{text or t('console.thinking')}[/]",
            spinner="dots",
            spinner_style=self.colors["accent"],
        )
        try:
            with self._status:
                yield
        finally:
            self._status = None

    def using_tool(self, name: str, arguments: dict) -> None:
        """Changes the animation's text according to the tool Echo is using."""
        key = f"action.{name}"
        action = t(key) if language.has(key) else t("console.using_tool", tool=name)
        if self._status:
            self._status.update(f"[muted]{action}…[/]")
        if self.show_tools:
            self.rich.print(f"  [muted]⚙ {name} {arguments or ''}[/]")

    def progress(self, text: str) -> None:
        """Changes the animation's text ("indexing tema2.pdf…")."""
        if self._status:
            self._status.update(f"[muted]{text}…[/]")

    def answer(self, text: str) -> None:
        """Echo's answer, formatted as markdown, inside a panel."""
        self.rich.print(
            Panel(
                Markdown(text.strip() or "…"),
                box=ROUNDED,
                border_style=self.colors["border"],
                title="[bold accent]Echo[/]",
                title_align="left",
                padding=(0, 1),
            )
        )

    def show_text(self, title: str, text: str) -> None:
        """A text exactly as it is, unformatted (what was copied...), in a panel.

        Text instead of Markdown: a "#" or a "*" in it shows as it is.
        """
        self.rich.print(
            Panel(
                Text(text.strip("\n")),
                box=ROUNDED,
                border_style=self.colors["border"],
                title=f"[muted]{title}[/]",
                title_align="left",
                padding=(0, 1),
            )
        )

    def alert(self, text: str) -> None:
        """A reminder or timer going off (it may come from another thread)."""
        self.rich.print(
            Panel(
                f"[bold warning]{text}[/]",
                box=ROUNDED,
                border_style=self.colors["warning"],
                title=f"[bold warning]⏰ {t('console.alert')}[/]",
                title_align="left",
                padding=(0, 1),
            )
        )

    def success(self, text: str) -> None:
        self.rich.print(f"[success]✓[/] {text}")

    def info(self, text: str) -> None:
        self.rich.print(f"[muted]{text}[/]")

    def error(self, text: str) -> None:
        self.rich.print(f"[error]✗ {text}[/]")

    def show(self, thing) -> None:
        """Shows anything rich can draw (tables, panels...). Used by the commands."""
        self.rich.print(thing)

    def clear(self) -> None:
        self.rich.clear()
