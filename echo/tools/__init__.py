"""Registro de herramientas de Echo.

Una herramienta es una función normal de Python con el decorador @herramienta.
El modelo no la ejecuta: solo ve su nombre, su docstring y sus parámetros, y
decide si quiere usarla. Nuestro código es quien la ejecuta de verdad.

Cómo escribir una herramienta (en su propio archivo dentro de echo/tools/):
- Docstring claro: la primera línea dice qué hace y cuándo usarla.
- Parámetros con tipo (str, int...) y explicados en la sección "Args:".
- Devuelve siempre un texto (str) con el resultado, que leerá el modelo.
"""

from collections.abc import Callable

# Todas las herramientas registradas: nombre -> función.
HERRAMIENTAS: dict[str, Callable[..., str]] = {}


def herramienta(funcion: Callable[..., str]) -> Callable[..., str]:
    """Decorador que registra una función como herramienta de Echo."""
    HERRAMIENTAS[funcion.__name__] = funcion
    return funcion


def ejecutar(nombre: str, argumentos: dict) -> str:
    """Ejecuta la herramienta que pide el modelo y devuelve el resultado como texto.

    Si algo sale mal, no rompemos el programa: devolvemos el error como texto
    para que el modelo se lo pueda explicar al usuario.
    """
    funcion = HERRAMIENTAS.get(nombre)
    if funcion is None:
        return f"Error: no existe ninguna herramienta llamada '{nombre}'."
    try:
        return str(funcion(**argumentos))
    except Exception as error:  # noqa: BLE001 (a propósito: una herramienta nunca debe tumbar a Echo)
        return f"Error al ejecutar '{nombre}': {error}"


# Importamos cada archivo de herramientas para que se registren.
# Van al final porque esos archivos usan el decorador definido arriba.
from echo.tools import apps, system, web  # noqa: F401
