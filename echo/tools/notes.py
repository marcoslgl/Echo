"""Notas rápidas: apuntar cosas, listas (como la de la compra) y consultarlas.

- Cada nota tiene un título y unas líneas: así "añade queso a la lista de la
  compra" solo añade una línea a la nota "Lista de la compra".
- Se guardan en data/notas.json (no se sube a git). Ojo: en texto normal, sin
  cifrar; mejor no apuntar contraseñas importantes.
- Borrar una nota o quitar algo de una lista pide confirmación.
"""

import json
from datetime import date

from echo.config import DATA
from echo.dates import day_name, strip_accents, today
from echo.tools import herramienta, requiere_confirmacion

ARCHIVO = DATA / "notes.json"

# Cada nota: {"id": 1, "titulo": "Lista de la compra", "lineas": ["leche", "pan"],
#             "creada": "2026-10-02", "modificada": "2026-10-02"}


# ---------------------------------------------------------------- guardar y cargar


def _cargar() -> list[dict]:
    if ARCHIVO.exists():
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    return []


def _guardar(notas: list[dict]) -> None:
    ARCHIVO.parent.mkdir(exist_ok=True)
    ARCHIVO.write_text(
        json.dumps(notas, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _normalizar(texto: str) -> str:
    """Para comparar sin importar mayúsculas ni tildes."""
    return strip_accents((texto or "").strip().lower())


def _buscar_por_titulo(notas: list[dict], titulo: str) -> list[dict]:
    """Notas cuyo título coincide. Si hay una exacta, solo esa; si no, las que
    contengan lo buscado ("compra" encuentra "Lista de la compra")."""
    buscado = _normalizar(titulo)
    if not buscado:
        return []
    exactas = [n for n in notas if _normalizar(n["titulo"]) == buscado]
    return exactas or [n for n in notas if buscado in _normalizar(n["titulo"])]


def _describir(nota: dict) -> str:
    """Una nota con su contenido, como texto."""
    contenido = "; ".join(nota["lineas"]) or "vacía"
    return f"Nota '{nota['titulo']}'. Contenido: {contenido}."


def todas_las_notas() -> list[dict]:
    """Todas las notas, la última modificada primero. La usa el comando /notes."""
    return sorted(_cargar(), key=lambda n: n["modificada"], reverse=True)


def notas_con_titulo(titulo: str) -> list[dict]:
    """Notas cuyo título coincide (vale una parte). La usa el comando /notes."""
    return _buscar_por_titulo(_cargar(), titulo)


def _elegir_una(coincidencias: list[dict], titulo: str) -> dict | str:
    """La nota si hay exactamente una; si no, un texto explicando el problema."""
    if not coincidencias:
        return f"No hay ninguna nota llamada '{titulo}'."
    if len(coincidencias) > 1:
        opciones = ", ".join(f"'{n['titulo']}'" for n in coincidencias)
        return f"Hay varias notas parecidas a '{titulo}': {opciones}. Pregunta al usuario cuál."
    return coincidencias[0]


# ---------------------------------------------------------------- herramientas


@herramienta
def crear_nota(titulo: str, contenido: str = "") -> str:
    """Apunta una nota nueva. Úsala para "apunta que...", "anota...", "haz una lista de...". Para añadir a una nota que ya existe usa anadir_a_nota.

    Args:
        titulo: Título corto, por ejemplo "Wifi de los abuelos" o "Lista de la compra".
        contenido: Lo que hay que apuntar. Si es una lista, separa los elementos con comas: "leche, pan, huevos".
    """
    titulo = (titulo or "").strip()
    if not titulo:
        return "Falta el título de la nota."
    notas = _cargar()
    if any(_normalizar(n["titulo"]) == _normalizar(titulo) for n in notas):
        return f"Ya existe una nota llamada '{titulo}'. Usa anadir_a_nota para añadirle cosas."

    lineas = [parte.strip() for parte in (contenido or "").split(",") if parte.strip()]
    nota = {
        "id": max((n["id"] for n in notas), default=0) + 1,
        "titulo": titulo,
        "lineas": lineas,
        "creada": today().isoformat(),
        "modificada": today().isoformat(),
    }
    notas.append(nota)
    _guardar(notas)
    return f"Nota guardada. {_describir(nota)}"


@herramienta
def anadir_a_nota(titulo: str, texto: str) -> str:
    """Añade una o varias cosas a una nota que ya existe, por ejemplo "añade queso a la lista de la compra". Si la nota no existe, la crea.

    Args:
        titulo: Título de la nota (vale una parte: "compra" para "Lista de la compra").
        texto: Lo que hay que añadir. Varias cosas separadas por comas: "queso, tomates".
    """
    nuevas = [parte.strip() for parte in (texto or "").split(",") if parte.strip()]
    if not nuevas:
        return "Falta qué añadir."
    notas = _cargar()
    coincidencias = _buscar_por_titulo(notas, titulo)
    if not coincidencias:
        return crear_nota(titulo, texto) + " (no existía, así que la he creado)"
    nota = _elegir_una(coincidencias, titulo)
    if isinstance(nota, str):
        return nota
    nota["lineas"].extend(nuevas)
    nota["modificada"] = today().isoformat()
    _guardar(notas)
    return f"Añadido. {_describir(nota)}"


@herramienta
def ver_notas() -> str:
    """Lista todas las notas guardadas con su contenido. Úsala para "¿qué notas tengo?"."""
    notas = _cargar()
    if not notas:
        return "No hay ninguna nota guardada."
    return "\n".join(_describir(n) for n in notas)


@herramienta
def leer_notas(texto: str) -> str:
    """Busca notas por palabras (en el título o en el contenido) y dice lo que pone. Úsala para "¿qué hay en la lista de la compra?", "¿qué apunté del wifi?"...

    Args:
        texto: Palabra o palabras a buscar, por ejemplo "compra" o "wifi".
    """
    buscado = _normalizar(texto)
    if not buscado:
        return "Falta qué buscar."
    encontradas = [
        n
        for n in _cargar()
        if buscado in _normalizar(n["titulo"])
        or any(buscado in _normalizar(linea) for linea in n["lineas"])
    ]
    if not encontradas:
        return f"No hay ninguna nota con '{texto}'."
    return "\n".join(
        f"{_describir(n)} (apuntada {day_name(date.fromisoformat(n['creada']))})"
        for n in encontradas
    )


def _pregunta_quitar(titulo: str, texto: str) -> str:
    return f"¿Quito '{texto}' de la nota '{titulo}'?"


@herramienta
@requiere_confirmacion(_pregunta_quitar)
def quitar_de_nota(titulo: str, texto: str) -> str:
    """Quita una cosa de una nota, por ejemplo "quita la leche de la lista de la compra". Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        titulo: Título de la nota (vale una parte: "compra").
        texto: Lo que hay que quitar, por ejemplo "leche".
    """
    notas = _cargar()
    nota = _elegir_una(_buscar_por_titulo(notas, titulo), titulo)
    if isinstance(nota, str):
        return nota
    buscado = _normalizar(texto)
    quedan = [linea for linea in nota["lineas"] if buscado not in _normalizar(linea)]
    if len(quedan) == len(nota["lineas"]):
        return f"No hay nada con '{texto}' en la nota '{nota['titulo']}'."
    nota["lineas"] = quedan
    nota["modificada"] = today().isoformat()
    _guardar(notas)
    return f"Quitado. {_describir(nota)}"


def _pregunta_borrar(titulo: str) -> str:
    nota = _elegir_una(_buscar_por_titulo(_cargar(), titulo), titulo)
    if isinstance(nota, str):
        return f"¿Borro la nota '{titulo}'?"
    return f"¿Borro la nota '{nota['titulo']}' entera?"


@herramienta
@requiere_confirmacion(_pregunta_borrar)
def borrar_nota(titulo: str) -> str:
    """Borra una nota entera. Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        titulo: Título de la nota (vale una parte: "wifi" para "Wifi de los abuelos").
    """
    notas = _cargar()
    nota = _elegir_una(_buscar_por_titulo(notas, titulo), titulo)
    if isinstance(nota, str):
        return nota
    notas.remove(nota)
    _guardar(notas)
    return f"Nota borrada: {nota['titulo']}."
