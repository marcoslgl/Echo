"""Echo's language: Spanish or English.

- Chosen the first time Echo starts and stored in data/language.txt (not
  tracked). Changed with /language or by asking ("switch to English").
- t("key") returns a user-facing text in the current language. The texts live
  in echo/texts/ (es.py and en.py for the interface, tools_es.py and
  tools_en.py for the tools), with the same keys in both languages.
- A change applies at once: whoever needs the language (the brain, the
  console...) asks current() every time instead of keeping it from startup.
"""

from echo.config import DATA
from echo.texts import en, es, tools_en, tools_es

FILE = DATA / "language.txt"
DEFAULT = "es"

# Code -> the language's name written in that language (to choose it).
LANGUAGES = {"es": "Español", "en": "English"}
# The interface's texts and the tools' texts (kept apart: there are many).
TEXTS = {"es": {**es.TEXTS, **tools_es.TEXTS}, "en": {**en.TEXTS, **tools_en.TEXTS}}

# Ways of saying each language, in both languages (no accents, lowercase).
# The codes ("es", "en") and the menu numbers only count when they are the whole
# answer: "es" and "en" are also Spanish words ("habla en español").
_NAMES = {
    "es": ("español", "espanol", "castellano", "spanish"),  # the ñ is kept
    "en": ("ingles", "english"),
}
_ALONE = {"es": "es", "1": "es", "en": "en", "2": "en"}

_current: str | None = None  # read from the file the first time it's needed


def chosen() -> bool:
    """Has the language ever been chosen? (If not, Echo asks on startup.)"""
    return FILE.exists()


def current() -> str:
    """The current language code: "es" or "en"."""
    global _current
    if _current is None:
        saved = FILE.read_text(encoding="utf-8").strip() if FILE.exists() else ""
        _current = saved if saved in LANGUAGES else DEFAULT
    return _current


def change(code: str) -> None:
    """Changes the language and stores it for next time."""
    global _current
    if code not in LANGUAGES:
        raise ValueError(f"Unknown language: {code}")
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(code, encoding="utf-8")
    _current = code


def parse_language(text: str) -> str | None:
    """ "inglés", "English", "en", "2"... -> "en". None if not understood."""
    # Without accents (not from echo.dates: it imports this module).
    clean = (text or "").strip().lower().translate(str.maketrans("áéíóú", "aeiou"))
    clean = clean.strip(" .")
    if clean in _ALONE:
        return _ALONE[clean]
    words = clean.replace(".", " ").replace(",", " ").split()
    for code, names in _NAMES.items():
        if any(w in names for w in words):
            return code
    return None


def has(key: str) -> bool:
    """Is there a text with this key (in Spanish, the reference language)?"""
    return key in TEXTS[DEFAULT]


def t(key: str, **values) -> str:
    """A user-facing text in the current language, with its blanks filled in.

    t("language.changed", language="English") -> "Language changed to English."
    If a language lacks a key, the Spanish one is used (it never breaks).
    """
    text = TEXTS[current()].get(key) or TEXTS[DEFAULT][key]
    return text.format(**values) if values else text


def language_name(code: str | None = None) -> str:
    """The name of a language (the current one by default), in the current one."""
    return t(f"language.name_{code or current()}")
