"""Guardar, retomar y exportar conversaciones (/save, /load, /export).

- Se guardan en data/conversaciones/, una por archivo .json (no se suben a git).
- El archivo lleva el historial entero, también los resultados de las
  herramientas: así, al retomarla, Echo sabe lo mismo que sabía.
- Exportar crea un .md legible en Documentos/Echo/, solo con lo que nos hemos
  escrito (sin los resultados de herramientas y sin el texto de los adjuntos).
"""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from echo.config import RAIZ
from echo.fechas import ahora, sin_tildes
from echo.tools.archivos import CARPETAS_DE_WINDOWS, _carpeta_de_windows

CARPETA = RAIZ / "data" / "conversaciones"

# Lo que adjuntos.py pega al mensaje por cada @archivo.
ADJUNTO = re.compile(
    r"\n*--- Archivo adjunto: (.+?) ---\n.*?\n--- Fin de \1 ---", re.DOTALL
)


@dataclass
class Guardada:
    """Una conversación guardada, sin cargar los mensajes."""

    nombre: str  # el del archivo, sin .json: "fotosintesis"
    titulo: str  # como lo escribí: "Fotosíntesis"
    guardada: datetime
    mensajes: int


def nombre_de_archivo(titulo: str) -> str:
    """'¿Qué es la fotosíntesis?' -> 'que-es-la-fotosintesis'."""
    limpio = sin_tildes(titulo.lower()).replace("ñ", "n")
    return re.sub(r"[^a-z0-9]+", "-", limpio).strip("-")[:60] or "conversacion"


def titulo_automatico(historial: list) -> str:
    """El principio de mi primer mensaje (sin adjuntos): 'resume el tema 3 de…'."""
    primero = next((m["content"] for m in historial if m["role"] == "user"), "")
    palabras = ADJUNTO.sub("", primero).split()
    titulo = " ".join(palabras[:7])
    return titulo + ("…" if len(palabras) > 7 else "") if titulo else "Conversación"


def _a_dict(mensaje) -> dict:
    """Un mensaje del historial como diccionario normal (para guardarlo en JSON).

    Los del modelo son objetos Message de la librería ollama; los míos y los
    de las herramientas ya son diccionarios.
    """
    if hasattr(mensaje, "model_dump"):
        return mensaje.model_dump(exclude_none=True)
    return dict(mensaje)


def _ruta(nombre: str) -> Path:
    return CARPETA / f"{nombre}.json"


def existe(nombre: str) -> bool:
    return _ruta(nombre).exists()


def guardar(nombre: str, titulo: str, historial: list) -> None:
    """Guarda (o sobrescribe) la conversación."""
    CARPETA.mkdir(parents=True, exist_ok=True)
    datos = {
        "titulo": titulo,
        "guardada": ahora().isoformat(timespec="seconds"),
        "mensajes": [_a_dict(m) for m in historial],
    }
    # Primero a un archivo temporal y luego se cambia el nombre: si algo falla
    # a mitad, la versión anterior sigue intacta.
    temporal = _ruta(nombre).with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=1), "utf-8")
    temporal.replace(_ruta(nombre))


def cargar(nombre: str) -> tuple[str, list[dict]]:
    """(título, mensajes) de una conversación guardada."""
    datos = json.loads(_ruta(nombre).read_text("utf-8"))
    return datos.get("titulo", nombre), datos.get("mensajes", [])


def listar() -> list[Guardada]:
    """Las conversaciones guardadas, de la más reciente a la más antigua."""
    guardadas = []
    for archivo in CARPETA.glob("*.json"):
        try:
            datos = json.loads(archivo.read_text("utf-8"))
            guardadas.append(
                Guardada(
                    nombre=archivo.stem,
                    titulo=datos.get("titulo", archivo.stem),
                    guardada=datetime.fromisoformat(datos["guardada"]),
                    mensajes=sum(
                        m.get("role") in ("user", "assistant")
                        and bool(m.get("content"))
                        for m in datos.get("mensajes", [])
                    ),
                )
            )
        except (OSError, ValueError, KeyError):
            continue  # un archivo roto no impide ver los demás
    return sorted(guardadas, key=lambda g: g.guardada, reverse=True)


def nombres() -> list[str]:
    """Para autocompletar /load y /export con Tab."""
    return [g.nombre for g in listar()]


def buscar(texto: str) -> str | None:
    """El nombre guardado que corresponde a lo que escribo (o None).

    Vale el nombre exacto, el título o el principio de cualquiera de ellos.
    """
    buscado = nombre_de_archivo(texto)
    guardadas = listar()
    for g in guardadas:
        if buscado in (g.nombre, nombre_de_archivo(g.titulo)):
            return g.nombre
    parecidas = [g.nombre for g in guardadas if g.nombre.startswith(buscado)]
    return parecidas[0] if len(parecidas) == 1 else None


def turnos(historial: list) -> list[tuple[str, str]]:
    """[(rol, texto)] con solo lo que se ve en el chat: mis mensajes y las
    respuestas de Echo con texto. Los adjuntos quedan como '📎 nombre'."""
    resultado = []
    for m in historial:
        texto = (m["content"] or "").strip()
        if m["role"] == "user":
            texto = ADJUNTO.sub(lambda a: f"\n📎 {a.group(1)}", texto).strip()
        if m["role"] in ("user", "assistant") and texto:
            resultado.append((m["role"], texto))
    return resultado


def carpeta_exportar() -> Path:
    """Documentos/Echo (la carpeta Documentos real, aunque esté en OneDrive)."""
    _etiqueta, guid, en_ingles = CARPETAS_DE_WINDOWS["documentos"]
    documentos = _carpeta_de_windows(guid) or Path.home() / en_ingles
    return documentos / "Echo"


def exportar(titulo: str, historial: list, usuario: str = "") -> Path:
    """Escribe la conversación en Markdown y devuelve dónde la ha dejado."""
    yo = usuario or "Tú"
    cabecera = f"# {titulo}\n\n_Exportada de Echo el {ahora():%d/%m/%Y a las %H:%M}._"
    bloques = [
        f"**{yo if rol == 'user' else 'Echo'}:**\n\n{texto}"
        for rol, texto in turnos(historial)
    ]
    contenido = cabecera + "\n\n" + "\n\n---\n\n".join(bloques) + "\n"

    carpeta = carpeta_exportar()
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / f"{ahora():%Y-%m-%d} {nombre_de_archivo(titulo)}.md"
    archivo.write_text(contenido, "utf-8")
    return archivo
