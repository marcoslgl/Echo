"""Controlar al propio Echo: apagarlo con una orden ("apágate", "cierra Echo").

La herramienta no cierra el programa de golpe: solo marca que hay que salir.
main.py lo mira después de cada respuesta, deja que Echo termine de despedirse
y sale limpiamente, igual que con /salir.
"""

import threading

from echo.tools import herramienta, requiere_confirmacion

# Se activa cuando he confirmado que quiero apagar Echo.
# threading.Event es un "interruptor" seguro entre hilos.
apagar = threading.Event()


@herramienta
@requiere_confirmacion(lambda: "¿Me apago?")
def apagar_echo() -> str:
    """Apaga y cierra Echo, el propio asistente. Úsala cuando el usuario diga "apágate", "cierra Echo", "sal" o "desconéctate". Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario. No sirve para cerrar otros programas."""
    apagar.set()
    return "Echo se cerrará al terminar esta respuesta. Despídete en una frase corta."
