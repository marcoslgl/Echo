"""Memoria a largo plazo: lo que le pido a Echo que recuerde ("recuerda que...").

- Cada recuerdo es una frase con su embedding (el mismo modelo del RAG),
  guardada en data/memoria.sqlite (no se sube a git).
- Antes de cada mensaje, el cerebro pide a nota() una nota para el
  modelo con los recuerdos que vienen al caso. Lo hace el código: no depende
  de que el modelo se acuerde de buscar.
- Si el mensaje empieza por "recuerda que...", nota() lo guarda él mismo,
  con mis palabras: el modelo a veces decía "lo recuerdo" sin guardar nada,
  o adornaba el dato. La herramienta recordar queda para otras formas.
- Si lo nuevo se parece a algo que ya recordaba, me pregunta si lo sustituye:
  el parecido solo no basta ("mi hermana se llama Ana" y "mi madre se llama
  Ana" se parecen más que una corrección de verdad).
"""

import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from echo import documentos
from echo.config import RAIZ
from echo.fechas import ahora, sin_tildes

BASE = RAIZ / "data" / "memoria.sqlite"
# Hasta este número de recuerdos, se le pasan todos al modelo (unos 400 tokens).
TODOS_HASTA = 12
# Con más, solo los que más se parecen a mi mensaje, y como mucho estos.
MAX_RELEVANTES = 6
UMBRAL = 0.40
# A partir de aquí, lo nuevo puede corregir a un recuerdo: se pregunta.
PARECIDO = 0.75
# A partir de aquí, es el mismo dato con otras palabras: no se duplica.
IGUAL = 0.97

# "Recuerda que...", "acuérdate de que...", "que no se te olvide que..."
# (sin tildes, porque el texto se compara ya sin ellas). "Recuérdame" no
# entra: eso es un recordatorio.
PIDE_RECORDAR = re.compile(
    r"^\s*(?:oye,?\s+|echo,?\s+)?"
    r"(?:recuerda|acuerdate(?: de)?|que no se te olvide|no (?:te )?olvides(?: de)?)"
    r",?\s+que\s+(.+)$",
    re.IGNORECASE | re.DOTALL,
)
# Si lleva cuándo ("mañana", "el lunes", "el 16", "16/10", "a las 10"), es un
# recordatorio o un evento, no un dato sobre mí: eso lo decide el modelo.
# Un número suelto no cuenta ("recuerda que tengo 2 hermanos" sí es un dato).
CUANDO = re.compile(
    r"\b(hoy|mañana|lunes|martes|miercoles|jueves|viernes|sabado|domingo"
    r"|(el|dia) \d{1,2}|\d{1,2}/\d{1,2}|a las? \d{1,2})\b"
)


@dataclass
class Recuerdo:
    id: int
    texto: str
    fecha: datetime


def _conectar() -> sqlite3.Connection:
    BASE.parent.mkdir(exist_ok=True)
    conexion = sqlite3.connect(BASE)
    conexion.execute(
        "CREATE TABLE IF NOT EXISTS recuerdos ("
        "id INTEGER PRIMARY KEY, texto TEXT, fecha TEXT, vector BLOB)"
    )
    return conexion


def todos() -> list[Recuerdo]:
    """Todos los recuerdos, del más antiguo al más nuevo."""
    with _conectar() as conexion:
        filas = conexion.execute(
            "SELECT id, texto, fecha FROM recuerdos ORDER BY id"
        ).fetchall()
    return [Recuerdo(i, t, datetime.fromisoformat(f)) for i, t, f in filas]


def _comparar(vector: list[float]) -> list[tuple[float, Recuerdo]]:
    """[(parecido, recuerdo)] de más a menos parecido a un vector."""
    with _conectar() as conexion:
        filas = conexion.execute(
            "SELECT id, texto, fecha, vector FROM recuerdos"
        ).fetchall()
    resultado = [
        (documentos.parecido(vector, blob), Recuerdo(i, t, datetime.fromisoformat(f)))
        for i, t, f, blob in filas
    ]
    return sorted(resultado, key=lambda par: par[0], reverse=True)


def _parecidos(pregunta: str) -> list[tuple[float, Recuerdo]]:
    """Los recuerdos de más a menos parecidos a una pregunta mía. La pregunta
    lleva la indicación que ayuda a Qwen3-Embedding a buscar."""
    return _comparar(documentos.vectores([documentos.INDICACION + pregunta])[0])


def guardar(texto: str, confirmar: Callable[[str], bool] | None = None) -> str:
    """Guarda un recuerdo y devuelve qué ha pasado, en una frase para el modelo.

    Si ya había uno casi igual, no lo duplica. Si había uno parecido (quizá
    lo estoy corrigiendo), me pregunta si lo sustituye; sin forma de
    preguntar, guarda los dos.
    """
    texto = " ".join(texto.split()).strip(" .")
    vector = documentos.vectores([texto])[0]
    parecidos = _comparar(vector)
    nota, anterior = parecidos[0] if parecidos else (0.0, None)
    fecha = ahora().isoformat(timespec="seconds")
    with _conectar() as conexion:
        if anterior and nota >= IGUAL:
            return f"Ya lo recordaba: «{anterior.texto}»."
        if (
            anterior
            and nota >= PARECIDO
            and confirmar
            and confirmar(f"Ya recordaba «{anterior.texto}». ¿Lo cambio por «{texto}»?")
        ):
            conexion.execute(
                "UPDATE recuerdos SET texto = ?, fecha = ?, vector = ? WHERE id = ?",
                (texto, fecha, documentos.a_bytes(vector), anterior.id),
            )
            return f"Guardado «{texto}» en lugar de «{anterior.texto}»."
        conexion.execute(
            "INSERT INTO recuerdos (texto, fecha, vector) VALUES (?, ?, ?)",
            (texto, fecha, documentos.a_bytes(vector)),
        )
        return f"Guardado en la memoria: «{texto}»."


def buscar(texto: str, cuantos: int = 3) -> list[tuple[float, Recuerdo]]:
    """Los recuerdos que más se parecen a un texto ("lo del pádel"), para olvidar."""
    return _parecidos(texto)[:cuantos]


def borrar(ids: list[int]) -> None:
    with _conectar() as conexion:
        conexion.executemany("DELETE FROM recuerdos WHERE id = ?", [(i,) for i in ids])


def relevantes(mensaje: str) -> list[str]:
    """Los recuerdos que pueden venir al caso para este mensaje mío."""
    recuerdos = todos()
    if len(recuerdos) <= TODOS_HASTA:
        return [r.texto for r in recuerdos]
    return [
        r.texto for nota, r in _parecidos(mensaje)[:MAX_RELEVANTES] if nota >= UMBRAL
    ]


def pide_recordar(mensaje: str) -> str | None:
    """'Recuerda que X' -> 'X'. None si no lo pide, o si lleva fecha u hora
    ("recuerda que mañana a las 10...": eso es un recordatorio)."""
    encontrado = PIDE_RECORDAR.match(sin_tildes(mensaje.lower()))
    if not encontrado:
        return None
    # El dato con mis mayúsculas y tildes: el mismo trozo del mensaje original.
    dato = mensaje[encontrado.start(1) :].strip()
    if CUANDO.search(sin_tildes(dato.lower())):
        return None
    return dato


def nota(
    mensaje: str, nombre: str, confirmar: Callable[[str], bool] | None = None
) -> tuple[str, tuple[str, dict, str] | None]:
    """Para el cerebro, antes de mi mensaje: (nota para el modelo, lo hecho).

    - La nota: lo que recuerda de mí que viene al caso.
    - Lo hecho: si he dicho "recuerda que...", se guarda aquí mismo y se
      devuelve como la herramienta que habría usado el modelo
      ("recordar", {"dato": ...}, resultado), para que el cerebro lo apunte
      así en el historial. Si no, None.
    """
    partes = []
    hecho = None
    dato = pide_recordar(mensaje)
    if dato:
        hecho = ("recordar", {"dato": dato}, guardar(dato, confirmar))

    # Solo habla de los datos sobre mí: con "responde con esto sin buscar" o
    # "es lo ÚNICO que sabes", el modelo dejaba de usar herramientas para todo
    # (respondía el tiempo de memoria).
    recuerdos = relevantes(mensaje)
    if recuerdos:
        lista = "\n".join(f"- {r}" for r in recuerdos)
        partes.append(
            f"Datos sobre {nombre} que te pidió recordar en otras conversaciones "
            "(con sus palabras); úsalos si vienen al caso. Sobre su vida no sabes "
            f"nada más.\n{lista}"
        )
    else:
        partes.append(
            f"De {nombre} no recuerdas nada de otras conversaciones: no te "
            "inventes datos sobre su vida."
        )
    return "\n\n".join(partes), hecho
