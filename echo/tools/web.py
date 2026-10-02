"""Herramientas para buscar en internet con DuckDuckGo (gratis y sin API key)."""

from datetime import datetime

from ddgs import DDGS

from echo.tools import herramienta

# Cuántos resultados le pasamos al modelo. Más resultados = más contexto
# para resumir, pero también respuestas más lentas.
MAX_RESULTADOS = 5


@herramienta
def buscar_en_internet(consulta: str) -> str:
    """Busca en internet y devuelve los primeros resultados. Úsala para datos concretos (quién ganó algo, cuánto mide, cuándo fue...) o cualquier cosa que no sepas con seguridad. Responde con los datos concretos que encuentres; no mandes al usuario a mirar los enlaces.

    Args:
        consulta: Lo que hay que buscar, con palabras clave claras. Por ejemplo: altura torre Eiffel
    """
    resultados = DDGS().text(consulta, region="es-es", max_results=MAX_RESULTADOS)
    if not resultados:
        return f"No he encontrado nada sobre '{consulta}'."

    # Un bloque de texto por resultado, que es lo que leerá el modelo.
    bloques = [
        f"{i}. {r.get('title', '')}\n{r.get('body', '')}\nFuente: {r.get('href', '')}"
        for i, r in enumerate(resultados, start=1)
    ]
    return "\n\n".join(bloques)


@herramienta
def buscar_noticias(tema: str) -> str:
    """Busca noticias recientes sobre un tema (con fecha y medio). Úsala solo para saber la actualidad general de un tema: qué ha pasado hoy o estos días. Para un dato concreto usa buscar_en_internet. Cuenta lo más relevante en dos o tres frases, sin listas.

    Args:
        tema: Tema de las noticias. Por ejemplo: inteligencia artificial
    """
    noticias = DDGS().news(tema, region="es-es", max_results=MAX_RESULTADOS)
    if not noticias:
        return f"No he encontrado noticias sobre '{tema}'."

    bloques = []
    for i, n in enumerate(noticias, start=1):
        # La fecha viene como "2026-09-29T06:29:00+00:00"; la dejamos en "29/09/2026".
        try:
            fecha = datetime.fromisoformat(n["date"]).strftime("%d/%m/%Y")
        except (KeyError, ValueError):
            fecha = "fecha desconocida"
        bloques.append(
            f"{i}. {n.get('title', '')} ({n.get('source', '')}, {fecha})\n{n.get('body', '')}"
        )
    return "\n\n".join(bloques)
