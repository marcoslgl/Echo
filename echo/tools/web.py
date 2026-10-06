"""Herramientas para buscar en internet con DuckDuckGo (gratis y sin API key)."""

import re
import time
from datetime import datetime

from ddgs import DDGS
from ddgs.exceptions import DDGSException

from echo.fechas import ahora
from echo.tools import herramienta

# Cuántos resultados le pasamos al modelo. Más resultados = más contexto
# para resumir, pero también respuestas más lentas.
MAX_RESULTADOS = 5

# DuckDuckGo falla a veces ("No results found") y a la siguiente funciona.
REINTENTOS = 3

# "el último mundial", "el presidente actual"...: sin año, la búsqueda devuelve
# sobre todo páginas antiguas. Les añadimos el año en curso.
RECIENTE = re.compile(
    r"\b(ultim[oa]s?|últim[oa]s?|actual(es)?|reciente(s)?)\b", re.IGNORECASE
)


def _buscar(tipo: str, consulta: str) -> list[dict] | None:
    """Resultados de DuckDuckGo ("text" o "news"), reintentando si falla.
    None si no ha respondido (no es lo mismo que "no hay nada")."""
    for intento in range(REINTENTOS):
        try:
            return getattr(DDGS(), tipo)(
                consulta, region="es-es", max_results=MAX_RESULTADOS
            )
        except DDGSException:
            time.sleep(1 + intento)
    return None


def _con_anio(consulta: str) -> str:
    """'ganador último mundial' -> 'ganador último mundial 2026'."""
    if RECIENTE.search(consulta) and not re.search(r"\b20\d\d\b", consulta):
        return f"{consulta} {ahora().year}"
    return consulta


@herramienta
def buscar_en_internet(consulta: str) -> str:
    """Busca en internet y devuelve los primeros resultados. Úsala para datos concretos (quién ganó algo, cuánto mide, cuándo fue...), para todo lo que haya podido cambiar desde 2024 ("el último", "el actual") o cualquier cosa que no sepas con seguridad. Responde con los datos concretos que encuentres; no mandes al usuario a mirar los enlaces.

    Args:
        consulta: Lo que hay que buscar, con palabras clave claras. Por ejemplo: altura torre Eiffel
    """
    consulta = _con_anio(consulta)
    resultados = _buscar("text", consulta)
    if resultados is None:
        return "La búsqueda ha fallado (DuckDuckGo no responde). Díselo al usuario; no respondas de memoria."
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
    noticias = _buscar("news", tema)
    if noticias is None:
        return "La búsqueda de noticias ha fallado (DuckDuckGo no responde). Díselo al usuario."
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
