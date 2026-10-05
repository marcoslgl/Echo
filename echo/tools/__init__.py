"""Registro de herramientas de Echo.

Una herramienta es una función normal de Python con el decorador @herramienta.
El modelo no la ejecuta: solo ve su nombre, su docstring y sus parámetros, y
decide si quiere usarla. Nuestro código es quien la ejecuta de verdad.

Cómo escribir una herramienta (en su propio archivo dentro de echo/tools/):
- Docstring claro: la primera línea dice qué hace y cuándo usarla.
- Parámetros con tipo (str, int...) y explicados en la sección "Args:".
- Devuelve siempre un texto (str) con el resultado, que leerá el modelo.
- Si la acción es peligrosa (borrar, enviar...), añade también
  @requiere_confirmacion para que Echo me pregunte antes de hacerla.
- Si la duda surge a mitad (p. ej. "no se ha cerrado, ¿lo fuerzo?"), usa
  preguntar_al_usuario() dentro de la herramienta.
"""

from collections.abc import Callable

# Lo que recibe el modelo cuando digo que no a una confirmación.
CANCELADA = (
    "Acción cancelada: el usuario ha dicho que no. Díselo en una frase, sin "
    "repetirla ni ofrecerte a hacerla otra vez."
)

# Todas las herramientas registradas: nombre -> función.
HERRAMIENTAS: dict[str, Callable[..., str]] = {}

# Función que me pregunta sí/no mientras se ejecuta una herramienta.
# La pone ejecutar() justo antes de llamar a la herramienta.
_confirmar_actual: Callable[[str], bool] | None = None


def herramienta(funcion: Callable[..., str]) -> Callable[..., str]:
    """Decorador que registra una función como herramienta de Echo."""
    HERRAMIENTAS[funcion.__name__] = funcion
    return funcion


def requiere_confirmacion(pregunta: Callable[..., str]):
    """Decorador que marca una herramienta como peligrosa.

    'pregunta' recibe los mismos argumentos que la herramienta y devuelve la
    pregunta que se me hará, por ejemplo: lambda nombre: f"¿Cierro {nombre}?"
    Se pone DEBAJO de @herramienta.
    """

    def marcar(funcion: Callable[..., str]) -> Callable[..., str]:
        funcion.pregunta_confirmacion = pregunta
        return funcion

    return marcar


def preguntar_al_usuario(pregunta: str) -> bool:
    """Me hace una pregunta de sí o no desde dentro de una herramienta.

    La pregunta la hace el código, no el modelo, así que siempre llega igual
    y el modelo no puede contestarla por mí. Si no hay forma de preguntarme,
    la respuesta es no: ante la duda, no se hace.
    """
    return _confirmar_actual is not None and _confirmar_actual(pregunta)


def ejecutar(
    nombre: str,
    argumentos: dict,
    confirmar: Callable[[str], bool] | None = None,
) -> str:
    """Ejecuta la herramienta que pide el modelo y devuelve el resultado como texto.

    'confirmar' es la función que me pregunta sí o no (la pone main.py).
    Si la herramienta es peligrosa y no la confirmo, NO se ejecuta. Si no hay
    forma de preguntarme (confirmar es None), tampoco: ante la duda, no se hace.

    Si algo sale mal, no rompemos el programa: devolvemos el error como texto
    para que el modelo se lo pueda explicar al usuario.
    """
    global _confirmar_actual
    _confirmar_actual = confirmar

    funcion = HERRAMIENTAS.get(nombre)
    if funcion is None:
        return f"Error: no existe ninguna herramienta llamada '{nombre}'."
    try:
        pregunta = getattr(funcion, "pregunta_confirmacion", None)
        if pregunta is not None and (
            confirmar is None or not confirmar(pregunta(**argumentos))
        ):
            return CANCELADA
        return str(funcion(**argumentos))
    except Exception as error:  # noqa: BLE001 (a propósito: una herramienta nunca debe tumbar a Echo)
        return f"Error al ejecutar '{nombre}': {error}"


# Importamos cada archivo de herramientas para que se registren.
# Van al final porque esos archivos usan el decorador definido arriba.
from echo.tools import (  # noqa: F401
    agenda,
    apps,
    archivos,
    calculadora,
    cerrar,
    control,
    conversiones,
    media,
    notes,
    portapapeles,
    reminders,
    spotify,
    system,
    weather,
    web,
)
