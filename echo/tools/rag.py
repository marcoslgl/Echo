"""Buscar dentro de mis documentos (RAG). El motor está en echo/documentos.py."""

from echo import documentos
from echo.tools import herramienta


@herramienta
def buscar_en_documentos(pregunta: str) -> str:
    """Busca en los documentos del usuario (apuntes, guías, prácticas, PDFs y Word de sus clases...) los fragmentos que responden a una pregunta. Úsala cuando pregunte por algo de sus clases (también su horario de clases o fechas de exámenes), sus apuntes o "mis documentos", o por algo que solo puede estar en sus archivos, aunque no diga qué archivo.

    Args:
        pregunta: La pregunta con palabras clave claras, por ejemplo "comandos de HDFS de la clase 5".
    """
    try:
        fragmentos = documentos.buscar(pregunta)
    except Exception as error:  # noqa: BLE001 (Ollama cerrado, índice roto...: se cuenta, no se rompe)
        return f"No he podido buscar en los documentos: {error}"
    if not fragmentos:
        return (
            "No hay nada sobre eso en los documentos del usuario. Díselo; no lo "
            "completes con lo que tú sepas."
        )
    bloques = [
        f"[{i}] Fuente: {f.ruta}\n{f.texto}" for i, f in enumerate(fragmentos, 1)
    ]
    return (
        "Fragmentos de los documentos del usuario:\n\n"
        + "\n\n".join(bloques)
        + "\n\nResponde SOLO con lo que digan estos fragmentos y di de qué archivo "
        "lo sacas (el nombre, sin la carpeta). Si no responden a la pregunta, dilo."
    )
