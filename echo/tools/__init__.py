"""Echo's tool registry.

A tool is a normal Python function with the @tool decorator. The model doesn't
run it: it only sees its name, its description and its parameters, and decides
whether to use it. Our code is what really runs it.

How to write a tool (in its own file inside echo/tools/):
- A clear docstring: the first line says what it does and when to use it. The
  docstring is the description in English; the Spanish one goes in
  echo/texts/tools_es.py (DESCRIPTIONS), with the same "Args:".
- Typed parameters (str, int...) explained in the "Args:" section, all with
  default values except the essential ones (the model sometimes omits them).
- Always returns a text (str) with the result, which the model will read. The
  texts go through t() so the model reads them in the user's language.
- If the action is dangerous (deleting, sending...), also add
  @needs_confirmation so that Echo asks the user before doing it.
- If the doubt comes up halfway (e.g. "it didn't close, force it?"), use
  ask_user() inside the tool.
- If the user must see a text as it is (without the model summarising it),
  use show_user().
"""

import functools
import re
from collections.abc import Callable

from echo.dates import strip_accents

# Not "from echo import language": the echo.tools.language submodule, imported
# at the end, would take that name in this module.
from echo.language import current, t
from echo.texts.tools_es import DESCRIPTIONS as SPANISH_DESCRIPTIONS

# Every registered tool: name -> function.
TOOLS: dict[str, Callable[..., str]] = {}

# Values the descriptions are filled with ("{apps}" -> the programs it can
# open, "{city}" -> the user's city). Each tool fills its own: a text, or a
# function that returns it in the current language.
DESCRIPTION_VALUES: dict[str, str | Callable[[], str]] = {}

# The function that asks the user yes/no while a tool runs. run() sets it
# right before calling the tool.
_current_confirm: Callable[[str], bool] | None = None

# The function that shows the user a text on screen (title, text). Also set by run().
_current_show: Callable[[str, str], None] | None = None

# What the user wrote this turn. Also set by run().
_current_request = ""


def cancelled() -> str:
    """What the model receives when the user says no to a confirmation."""
    return t("tools.cancelled")


def tool(function: Callable[..., str]) -> Callable[..., str]:
    """Decorator that registers a function as an Echo tool."""
    TOOLS[function.__name__] = function
    return function


def needs_confirmation(question: Callable[..., str]):
    """Decorator that marks a tool as dangerous.

    'question' receives the same arguments as the tool and returns the question
    the user will be asked, e.g.: lambda name: f"Close {name}?"
    It goes BELOW @tool.
    """

    def mark(function: Callable[..., str]) -> Callable[..., str]:
        function.confirmation_question = question
        return function

    return mark


def ask_user(question: str) -> bool:
    """Asks the user a yes/no question from inside a tool.

    The code asks, not the model, so it always arrives the same way and the
    model can't answer it for the user. If there's no way to ask, the answer
    is no: when in doubt, nothing is done.
    """
    return _current_confirm is not None and _current_confirm(question)


def show_user(title: str, text: str) -> bool:
    """Shows the user a text on screen as it is, from inside a tool.

    The code draws it, not the model: so it comes out whole and unchanged (the
    model tends to summarise what it should copy). Returns False if there's no
    screen to show it on; then the tool passes the text to the model.
    """
    if _current_show is None:
        return False
    _current_show(title, text)
    return True


def user_request() -> str:
    """What the user wrote this turn (trimmed), to remind the model of it.

    After reading a long text, the model sometimes forgets what it was asked
    (it described it instead of translating it). Repeating the request after
    the text fixes it: the model pays more attention to what it reads last.
    """
    return _current_request


# ---------------------------------------------------------------- descriptions


def description(name: str) -> str:
    """A tool's description for the model, in the current language and filled in."""
    text = TOOLS[name].__doc__ or ""
    if current() == "es":
        text = SPANISH_DESCRIPTIONS.get(name, text)
    for key, value in DESCRIPTION_VALUES.items():
        text = text.replace("{" + key + "}", value() if callable(value) else value)
    return text


def _described(function: Callable[..., str], text: str) -> Callable[..., str]:
    """A copy of the tool with another docstring: the ollama library builds
    what the model sees from the docstring and the signature (which the copy
    keeps, thanks to functools.wraps)."""

    @functools.wraps(function)
    def copy(*args, **kwargs):
        return function(*args, **kwargs)

    copy.__doc__ = text
    return copy


@functools.cache
def _for_model(code: str) -> tuple[Callable[..., str], ...]:
    """The copies for one language (made once: they never change while Echo is open)."""
    return tuple(_described(f, description(name)) for name, f in TOOLS.items())


def for_model() -> list[Callable[..., str]]:
    """The tools as the model must see them: with the current language's descriptions."""
    return list(_for_model(current()))


# ---------------------------------------------------------------- matching texts

# Words that don't help to search ("borra LOS exámenes DE física", "delete ALL
# THE exams"), in both languages.
STOP_WORDS = {
    # Spanish
    "todo",
    "todos",
    "lo",
    "que",
    "haya",
    "hay",
    "para",
    "al",
    "en",
    "agenda",
    "evento",
    "eventos",
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "unos",
    "unas",
    "de",
    "del",
    "mi",
    "mis",
    "y",
    # English
    "the",
    "a",
    "an",
    "all",
    "every",
    "everything",
    "of",
    "for",
    "on",
    "my",
    "and",
    "calendar",
    "event",
    "events",
}


def matches(wanted: str, text: str, if_no_words: bool = False) -> bool:
    """Does what the model is looking for match this title?

    By words, ignoring accents and case and accepting plurals: "los exámenes"
    matches "Examen de física", and "dentist appointments" "Dentist appointment".
    """
    text = strip_accents(text.lower())
    words = [w for w in strip_accents(wanted.lower()).split() if w not in STOP_WORDS]
    if not words:  # only stop words ("todo lo que haya")
        return if_no_words
    # Each word (or its singular: "examenes" -> "examen", "citas" -> "cita").
    return all(
        any(
            form and form in text
            for form in (w, w.removesuffix("es"), w.removesuffix("s"))
        )
        for w in words
    )


def is_yes(value) -> bool:
    """A yes/no parameter from the model, which sometimes arrives as text ("true")."""
    return str(value).strip().lower() in ("true", "1", "si", "sí", "yes")


def asks_for_several() -> bool:
    """Does the user's message talk about several? ("las citas", "los exámenes",
    "todas", "ambas", "all", "both"). The model sometimes doesn't set all=true
    even when the user says so."""
    return bool(
        re.search(
            r"\b(todas|todos|ambas|ambos|las|los|all|both|every|these|those)\b",
            strip_accents(_current_request.lower()),
        )
    )


# ---------------------------------------------------------------- running


def run(
    name: str,
    arguments: dict,
    confirm: Callable[[str], bool] | None = None,
    show: Callable[[str, str], None] | None = None,
    request: str = "",
) -> str:
    """Runs the tool the model asks for and returns the result as text.

    'confirm' is the function that asks the user yes or no (main.py sets it),
    and 'show' the one that shows them a text on screen. 'request' is what the
    user wrote this turn.
    If the tool is dangerous and the user doesn't confirm it, it is NOT run. If
    there's no way to ask (confirm is None), it isn't either: when in doubt,
    nothing is done.

    If something goes wrong, the program doesn't break: the error is returned
    as text so the model can explain it to the user.
    """
    global _current_confirm, _current_show, _current_request
    _current_confirm = confirm
    _current_show = show
    _current_request = request[:300]

    function = TOOLS.get(name)
    if function is None:
        return t("tools.unknown", name=name)
    try:
        question = getattr(function, "confirmation_question", None)
        if question is not None and (
            confirm is None or not confirm(question(**arguments))
        ):
            return cancelled()
        return str(function(**arguments))
    except Exception as error:  # noqa: BLE001 (on purpose: a tool must never bring Echo down)
        return t("tools.failed", name=name, error=error)


# Each tools file is imported so that its tools get registered.
# At the end because those files use the decorator defined above.
from echo.tools import (  # noqa: F401
    apps,
    calculator,
    calendar,
    clipboard,
    close,
    control,
    conversions,
    files,
    language,
    media,
    memory,
    notes,
    open_file,
    rag,
    reminders,
    spotify,
    system,
    weather,
    web,
)
