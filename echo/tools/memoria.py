"""Recordar datos sobre mí entre sesiones, y olvidarlos. El motor está en echo/memory.py."""

from echo import memory
from echo.tools import CANCELADA, es_si, herramienta, pide_varios, preguntar_al_usuario

# Por debajo de esto, el recuerdo no tiene que ver con lo que quiero olvidar.
UMBRAL_OLVIDAR = 0.45


@herramienta
def recordar(dato: str) -> str:
    """Guarda para siempre un dato sobre el usuario, para usarlo en otras conversaciones. Úsala cuando lo pida ("recuerda que...", "acuérdate de que...", "que no se te olvide que...") y cuando corrija algo que ya recordabas. Para citas o tareas con fecha usa la agenda o los recordatorios, no esto.

    Args:
        dato: El dato con lo que ha dicho, sin añadir nada, por ejemplo "Prefiere las respuestas cortas" o "Su club entrena los martes".
    """
    dato = (dato or "").strip()
    if not dato:
        return "Falta qué hay que recordar."
    try:
        # Si se parece a algo que ya recordaba, guardar() me pregunta si lo cambia.
        return memory.guardar(dato, preguntar_al_usuario)
    except Exception as error:  # noqa: BLE001 (Ollama cerrado...: se cuenta, no se rompe)
        return f"No he podido guardarlo: {error}"


@herramienta
def olvidar(texto: str, todos: bool = False) -> str:
    """Borra de la memoria uno o varios datos que se guardaron con recordar. Úsala cuando diga "olvida que...", "olvida lo de...". Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        texto: De qué trata lo que hay que olvidar, por ejemplo "pádel".
        todos: true si quiere olvidar varios ("olvida todo lo del pádel"); si no, false.
    """
    try:
        encontrados = [
            r for nota, r in memory.buscar(texto, cuantos=5) if nota >= UMBRAL_OLVIDAR
        ]
    except Exception as error:  # noqa: BLE001
        return f"No he podido mirar la memoria: {error}"
    if not encontrados:
        return f"No recuerdo nada sobre '{texto}'."
    if not (es_si(todos) or pide_varios()):
        encontrados = encontrados[:1]  # el que más se parece

    lista = "; ".join(f"«{r.texto}»" for r in encontrados)
    if not preguntar_al_usuario(f"¿Olvido {lista}?"):
        return CANCELADA
    memory.borrar([r.id for r in encontrados])
    return f"Olvidado: {lista}."
