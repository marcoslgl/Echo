"""Cambiar el idioma de Echo hablando ("cambia el idioma a inglés", "switch to Spanish").

Lo mismo que el comando /language. El cambio vale al momento: en esta misma
respuesta el modelo ya recibe la personalidad del idioma nuevo.
"""

from echo import language
from echo.language import language_name, t
from echo.tools import herramienta


@herramienta
def cambiar_idioma(idioma_nuevo: str) -> str:
    """Cambia el idioma en el que habla Echo (español o inglés). Úsala solo si pide cambiar de idioma: "cambia el idioma a inglés", "habla en inglés", "switch to Spanish", "change the language".

    Args:
        idioma_nuevo: "español" o "inglés" ("spanish" o "english").
    """
    codigo = language.parse_language(idioma_nuevo)
    if codigo is None:
        return t("language.unknown")
    if codigo == language.current():
        return t("language.already", language=language_name(codigo))
    language.change(codigo)
    # Ya en el idioma nuevo: la orden para el modelo y el nombre del idioma.
    return t("language.tool_result", language=language_name(codigo))
