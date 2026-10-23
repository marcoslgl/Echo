"""RAG: buscar dentro de mis documentos (apuntes, PDFs, Word...).

Cómo funciona:
1. Indexar: cada documento de las carpetas permitidas (las mismas que
   puede leer Echo) se trocea en fragmentos de unos 1000 caracteres, y de
   cada fragmento se calcula su "embedding": una lista de 1024 números que
   resume de qué habla. Se guarda todo en data/documentos.sqlite.
2. Buscar: se calcula el embedding de la pregunta y se comparan los
   números. Los fragmentos que hablan de lo mismo tienen números parecidos
   aunque no usen las mismas palabras ("entropía" encuentra "desorden").
3. Al día: se guarda la fecha de modificación y el tamaño de cada archivo.
   Antes de buscar se comparan y solo se vuelve a indexar lo nuevo o lo
   cambiado; lo borrado se quita.

Los embeddings los calcula Ollama con qwen3-embedding:0.6b (local y gratis).
"""

import re
import sqlite3
import threading
from array import array
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from ollama import Client

from echo.config import RAIZ, cargar_config
from echo.tools import archivos

BASE = RAIZ / "data" / "documentos.sqlite"
MODELO = "qwen3-embedding:0.6b"
EXTENSIONES = {".pdf", ".docx", ".txt", ".md"}
MAX_TAMANO = 30 * 1024 * 1024  # 30 MB: más es raro que sea un apunte
TROZO = 1000  # caracteres por fragmento
SOLAPE = 150  # caracteres que se repiten entre fragmentos, para no cortar ideas
POR_LOTE = 16  # fragmentos que se mandan juntos a Ollama
# Por debajo de este parecido, el fragmento no tiene que ver con la pregunta
# (probado: "receta de tortilla" daba 0,25 con mis apuntes; "mi horario", 0,42).
UMBRAL = 0.35
# Si cambia cómo se trocea, se sube este número y todo se vuelve a indexar.
VERSION = 3
# Por qué un documento no tiene fragmentos (en /docs se resumen, no se listan).
SIN_TEXTO = "sin texto (si es un PDF, puede que sea escaneado)"
MUY_CORTO = "demasiado corto"
# Siempre el mismo num_ctx: si cambia, Ollama vuelve a cargar el modelo.
OPCIONES = {"num_ctx": 2048}
# Qwen3-Embedding busca mejor si la pregunta (no los documentos) lleva esta indicación.
INDICACION = (
    "Instruct: Given a question, retrieve passages from the user's documents "
    "that answer it\nQuery: "
)

# Solo un hilo indexando a la vez (al abrir Echo y antes de buscar).
_candado = threading.Lock()


@dataclass
class Fragmento:
    ruta: str  # como la ve el usuario: "Escritorio/ModelosIA/tema2.pdf"
    texto: str
    parecido: float  # de -1 a 1: cuanto más alto, más habla de lo mismo


@cache
def _cliente() -> Client:
    """Siempre el mismo cliente: abrir una conexión nueva a "localhost" en
    Windows tarda ~2 s (prueba antes IPv6, donde Ollama no escucha)."""
    return Client(host=cargar_config()["cerebro"]["host"])


def _conectar() -> sqlite3.Connection:
    BASE.parent.mkdir(exist_ok=True)
    conexion = sqlite3.connect(BASE)
    conexion.executescript(
        """
        CREATE TABLE IF NOT EXISTS archivos (
            ruta TEXT PRIMARY KEY,   -- ruta completa en el disco
            mtime REAL,              -- fecha de modificación
            tamano INTEGER,
            trozos INTEGER,
            error TEXT               -- por qué no se ha podido leer (o NULL)
        );
        CREATE TABLE IF NOT EXISTS trozos (
            ruta TEXT,
            numero INTEGER,
            texto TEXT,
            vector BLOB              -- los 1024 números, en binario
        );
        CREATE INDEX IF NOT EXISTS trozos_ruta ON trozos(ruta);
        """
    )
    # Índice de una versión anterior (se troceaba distinto): se vacía y
    # la próxima sincronización lo vuelve a hacer entero.
    if conexion.execute("PRAGMA user_version").fetchone()[0] != VERSION:
        conexion.execute("DELETE FROM archivos")
        conexion.execute("DELETE FROM trozos")
        conexion.execute(f"PRAGMA user_version = {VERSION}")
        conexion.commit()
    return conexion


def trocear(texto: str) -> list[str]:
    """Parte un texto en fragmentos de ~TROZO caracteres que se solapan un poco,
    cortando por un espacio para no partir palabras."""
    texto = re.sub(r"[ \t]+", " ", texto)
    # Algunos PDF salen con una palabra por línea ("Escribirlas\n \na\n \nmano"):
    # si casi todas las líneas tienen una sola palabra, se junta todo.
    lineas = [linea for linea in texto.split("\n") if linea.strip()]
    if lineas and sum(len(linea.split()) == 1 for linea in lineas) > 0.6 * len(lineas):
        texto = " ".join(texto.split())
    texto = re.sub(r"\n\s*\n\s*", "\n\n", texto).strip()
    trozos, inicio = [], 0
    while inicio < len(texto):
        fin = min(inicio + TROZO, len(texto))
        if fin < len(texto):
            espacio = texto.rfind(" ", inicio + TROZO // 2, fin)
            fin = espacio if espacio > 0 else fin
        trozo = texto[inicio:fin].strip()
        if len(trozo) > 40:  # un trozo de 3 palabras no dice nada
            trozos.append(trozo)
        if fin >= len(texto):
            break
        inicio = max(fin - SOLAPE, inicio + 1)
    return trozos


def vectores(textos: list[str]) -> list[list[float]]:
    """Los embeddings de unos textos. También los usa la memoria (memory.py)."""
    respuesta = _cliente().embed(
        model=MODELO, input=textos, options=OPCIONES, keep_alive="5m"
    )
    return respuesta.embeddings


def a_bytes(vector: list[float]) -> bytes:
    """Un vector en binario, para guardarlo en SQLite (4 bytes por número)."""
    return array("f", vector).tobytes()


def parecido(consulta: list[float], guardado: bytes) -> float:
    """De -1 a 1: cuánto se parecen dos vectores (uno ya en binario).

    Los vectores de Ollama vienen normalizados (longitud 1): el producto
    escalar es directamente el parecido (coseno).
    """
    vector = array("f")
    vector.frombytes(guardado)
    return sum(a * b for a, b in zip(consulta, vector, strict=True))


def documentos_en_disco() -> dict[Path, tuple[float, int]]:
    """{ruta: (fecha de modificación, tamaño)} de los documentos permitidos,
    sin los que estén dentro de una carpeta de documentos.excluir."""
    # En las carpetas excluidas ni se entra: recorrer los ~1000 archivos de
    # unos datos de práctica tardaba 0,7 s en cada búsqueda.
    excluir = frozenset(
        str(nombre).strip().lower()
        for nombre in cargar_config().get("documentos", {}).get("excluir") or []
    )
    encontrados = {}
    for carpeta in archivos.PERMITIDAS.values():
        for ruta in archivos.recorrer(carpeta, excluir=excluir):
            if ruta.suffix.lower() not in EXTENSIONES:
                continue
            try:
                datos = ruta.stat()
            except OSError:
                continue
            if 0 < datos.st_size <= MAX_TAMANO:
                encontrados[ruta] = (datos.st_mtime, datos.st_size)
    return encontrados


def sincronizar(avisar=None) -> dict[str, int]:
    """Pone el índice al día: indexa lo nuevo y lo cambiado, quita lo borrado.

    'avisar' (opcional) recibe un texto por cada archivo que se indexa
    ("indexando Escritorio/ModelosIA/tema2.pdf"), para enseñar el progreso.
    Devuelve cuántos hay de cada: {"nuevos", "cambiados", "borrados", "errores"}.
    """
    with _candado, _conectar() as conexion:
        en_disco = documentos_en_disco()
        guardados = {
            Path(ruta): (mtime, tamano)
            for ruta, mtime, tamano in conexion.execute(
                "SELECT ruta, mtime, tamano FROM archivos"
            )
        }
        resumen = {"nuevos": 0, "cambiados": 0, "borrados": 0, "errores": 0}

        for ruta in guardados.keys() - en_disco.keys():
            conexion.execute("DELETE FROM archivos WHERE ruta = ?", (str(ruta),))
            conexion.execute("DELETE FROM trozos WHERE ruta = ?", (str(ruta),))
            resumen["borrados"] += 1

        for ruta, (mtime, tamano) in en_disco.items():
            if guardados.get(ruta) == (mtime, tamano):
                continue  # igual que la última vez: nada que hacer
            resumen["cambiados" if ruta in guardados else "nuevos"] += 1
            if avisar:
                avisar(f"indexando {archivos.mostrar(ruta)}")
            error = _indexar(conexion, ruta)
            if error:
                resumen["errores"] += 1
            conexion.execute(
                "INSERT OR REPLACE INTO archivos VALUES (?, ?, ?, "
                "(SELECT COUNT(*) FROM trozos WHERE ruta = ?), ?)",
                (str(ruta), mtime, tamano, str(ruta), error),
            )
            conexion.commit()  # archivo a archivo: si se corta, lo hecho se queda
        return resumen


def _indexar(conexion: sqlite3.Connection, ruta: Path) -> str | None:
    """Trocea un archivo y guarda sus vectores. Devuelve el error, si lo hay."""
    conexion.execute("DELETE FROM trozos WHERE ruta = ?", (str(ruta),))
    try:
        texto = archivos.leer_texto(ruta)
    except Exception as error:  # noqa: BLE001 (PDF roto, protegido...: se apunta y se sigue)
        return f"no se puede leer: {error}"
    trozos = trocear(texto)
    if not trozos:
        if not texto.replace("[Página", "").strip(" \n0123456789]"):
            # Típico de un PDF escaneado: son fotos de páginas, sin texto.
            return SIN_TEXTO
        return MUY_CORTO  # unas pocas palabras: nada que buscar
    for inicio in range(0, len(trozos), POR_LOTE):
        lote = trozos[inicio : inicio + POR_LOTE]
        for numero, (trozo, vector) in enumerate(
            zip(lote, vectores(lote), strict=True), start=inicio
        ):
            conexion.execute(
                "INSERT INTO trozos VALUES (?, ?, ?, ?)",
                (str(ruta), numero, trozo, a_bytes(vector)),
            )
    return None


def buscar(pregunta: str, cuantos: int = 3) -> list[Fragmento]:
    """Los fragmentos de mis documentos que más tienen que ver con la pregunta.

    3 y no más: con 38 herramientas y la memoria, 4 fragmentos dejaban el
    prompt en ~7700 de 8192 tokens, sin sitio para respuestas largas.
    """
    sincronizar()  # por si he añadido o cambiado algo desde la última vez
    consulta = vectores([INDICACION + pregunta])[0]
    with _conectar() as conexion:
        resultados = [
            (parecido(consulta, blob), ruta, texto)
            for ruta, texto, blob in conexion.execute(
                "SELECT ruta, texto, vector FROM trozos"
            )
        ]
    resultados.sort(reverse=True)
    elegidos, vistos = [], set()
    for nota, ruta, texto in resultados:
        if nota < UMBRAL or len(elegidos) == cuantos:
            break
        if texto in vistos:
            continue  # el mismo archivo copiado en dos carpetas: una vez basta
        vistos.add(texto)
        elegidos.append(Fragmento(archivos.mostrar(Path(ruta)), texto, nota))
    return elegidos


def indexados() -> list[tuple[str, int, str | None]]:
    """[(ruta para mostrar, nº de fragmentos, error)] de lo que hay en el índice."""
    with _conectar() as conexion:
        filas = conexion.execute(
            "SELECT ruta, trozos, error FROM archivos ORDER BY ruta"
        ).fetchall()
    return [(archivos.mostrar(Path(r)), t, e) for r, t, e in filas]
