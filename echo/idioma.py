"""Idioma de Echo: español o inglés.

- Se elige al abrir Echo por primera vez y se guarda en data/idioma.txt (no se
  sube a git). Se cambia con /language o diciéndoselo ("cambia el idioma a inglés").
- t("clave") devuelve el texto de la interfaz en el idioma elegido. Los textos
  están en echo/textos/es.py y echo/textos/en.py, con las mismas claves.
- El cambio vale al momento: quien lo necesite (el cerebro, la consola...)
  pregunta actual() cada vez, en vez de guardárselo al arrancar.
"""

from echo.config import RAIZ
from echo.fechas import sin_tildes
from echo.textos import en, es

ARCHIVO = RAIZ / "data" / "idioma.txt"
POR_DEFECTO = "es"

# Código -> nombre del idioma escrito en ese idioma (para elegirlo).
IDIOMAS = {"es": "Español", "en": "English"}
TEXTOS = {"es": es.TEXTOS, "en": en.TEXTOS}

# Formas de decir cada idioma, en los dos idiomas (ya sin tildes ni mayúsculas).
# Los códigos ("es", "en") y los números del menú solo valen si son todo lo que
# se ha escrito: "es" y "en" también son palabras ("habla en español").
_NOMBRES = {
    "es": ("español", "espanol", "castellano", "spanish"),  # sin_tildes no quita la ñ
    "en": ("ingles", "english"),
}
_SOLOS = {"es": "es", "1": "es", "en": "en", "2": "en"}

_actual: str | None = None  # se lee del archivo la primera vez que hace falta


def elegido() -> bool:
    """¿Se ha elegido ya el idioma alguna vez? (Si no, se pregunta al abrir.)"""
    return ARCHIVO.exists()


def actual() -> str:
    """Código del idioma de ahora: "es" o "en"."""
    global _actual
    if _actual is None:
        guardado = (
            ARCHIVO.read_text(encoding="utf-8").strip() if ARCHIVO.exists() else ""
        )
        _actual = guardado if guardado in IDIOMAS else POR_DEFECTO
    return _actual


def cambiar(codigo: str) -> None:
    """Cambia el idioma y lo guarda para las próximas veces."""
    global _actual
    if codigo not in IDIOMAS:
        raise ValueError(f"Idioma desconocido: {codigo}")
    ARCHIVO.parent.mkdir(exist_ok=True)
    ARCHIVO.write_text(codigo, encoding="utf-8")
    _actual = codigo


def leer_idioma(texto: str) -> str | None:
    """ "inglés", "English", "en", "2"... -> "en". None si no lo entiende."""
    limpio = sin_tildes((texto or "").strip().lower()).strip(" .")
    if limpio in _SOLOS:
        return _SOLOS[limpio]
    palabras = limpio.replace(".", " ").replace(",", " ").split()
    for codigo, nombres in _NOMBRES.items():
        if any(p in nombres for p in palabras):
            return codigo
    return None


def t(clave: str, **datos) -> str:
    """Texto de la interfaz en el idioma de ahora, con sus huecos rellenos.

    t("idioma_cambiado", idioma="English") -> "Language changed to English."
    Si a un idioma le falta una clave, se usa la del español (nunca se rompe).
    """
    texto = TEXTOS[actual()].get(clave) or TEXTOS[POR_DEFECTO][clave]
    return texto.format(**datos) if datos else texto
