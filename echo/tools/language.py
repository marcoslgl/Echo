"""Changing Echo's language by asking ("cambia el idioma a inglés", "switch to Spanish").

The same as the /language command. The change applies at once: in this very
answer the model already gets the new language's personality.
"""

from echo import language
from echo.language import language_name, t
from echo.tools import tool


@tool
def change_language(new_language: str) -> str:
    """Changes the language Echo speaks (Spanish or English). Use it only if asked to change the language: "switch to Spanish", "speak Spanish", "change the language", "cambia el idioma a español".

    Args:
        new_language: "english" or "spanish" ("inglés" or "español").
    """
    code = language.parse_language(new_language)
    if code is None:
        return t("language.unknown")
    if code == language.current():
        return t("language.already", language=language_name(code))
    language.change(code)
    # Already in the new language: the order for the model and the language's name.
    return t("language.tool_result", language=language_name(code))
