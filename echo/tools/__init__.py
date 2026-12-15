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
- Si hay que enseñarme un texto tal cual (sin que el modelo lo resuma), usa
  mostrar_al_usuario().
"""

import re
from collections.abc import Callable

from echo.fechas import sin_tildes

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

# Función que me enseña un texto en pantalla (título, texto). También la pone ejecutar().
_mostrar_actual: Callable[[str, str], None] | None = None

# Lo que he escrito en este turno. También lo pone ejecutar().
_peticion_actual = ""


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


def mostrar_al_usuario(titulo: str, texto: str) -> bool:
    """Me enseña un texto en pantalla tal cual, desde dentro de una herramienta.

    Lo pinta el código, no el modelo: así sale entero y sin cambios (el modelo
    tiende a resumir lo que debería copiar). Devuelve False si no hay pantalla
    donde enseñarlo; entonces la herramienta le pasa el texto al modelo.
    """
    if _mostrar_actual is None:
        return False
    _mostrar_actual(titulo, texto)
    return True


def peticion_del_usuario() -> str:
    """Lo que he escrito en este turno (recortado), para recordárselo al modelo.

    Tras leer un texto largo, el modelo a veces olvida qué le había pedido
    (lo describía en vez de traducirlo). Repetir la petición después del
    texto lo arregla: el modelo hace más caso a lo último que lee.
    """
    return _peticion_actual


# Palabras que no ayudan a buscar ("borra LOS exámenes DE física", "TODO LO
# QUE HAYA PARA el 16").
PALABRAS_VACIAS = {
    "todo",
    "todos",
    "lo",
    "que",
    "haya",
    "hay",
    "para",
    "al",
    "en",
    "agenda",
    "evento",
    "eventos",
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "unos",
    "unas",
    "de",
    "del",
    "mi",
    "mis",
    "y",
}


def coincide(buscado: str, texto: str, si_no_hay_palabras: bool = False) -> bool:
    """¿Encaja lo que busca el modelo con este título?

    Por palabras, sin tildes ni mayúsculas y aceptando plurales: "los exámenes"
    encaja con "Examen de física", y "cita alergología" con "Cita de alergología".
    """
    texto = sin_tildes(texto.lower())
    palabras = [
        p for p in sin_tildes(buscado.lower()).split() if p not in PALABRAS_VACIAS
    ]
    if not palabras:  # solo palabras vacías ("todo lo que haya")
        return si_no_hay_palabras
    # Cada palabra (o su singular: "examenes" -> "examen", "citas" -> "cita").
    return all(
        any(
            forma and forma in texto
            for forma in (p, p.removesuffix("es"), p.removesuffix("s"))
        )
        for p in palabras
    )


def es_si(valor) -> bool:
    """Un parámetro sí/no del modelo, que a veces llega como texto ("true")."""
    return str(valor).strip().lower() in ("true", "1", "si", "sí", "yes")


def pide_varios() -> bool:
    """¿Mi mensaje habla de varios? ("las citas", "los exámenes", "todas",
    "ambas", "las dos"). El modelo a veces no marca todos=true aunque lo diga."""
    return bool(
        re.search(
            r"\b(todas|todos|ambas|ambos|las|los)\b",
            sin_tildes(_peticion_actual.lower()),
        )
    )


def ejecutar(
    nombre: str,
    argumentos: dict,
    confirmar: Callable[[str], bool] | None = None,
    mostrar: Callable[[str, str], None] | None = None,
    peticion: str = "",
) -> str:
    """Ejecuta la herramienta que pide el modelo y devuelve el resultado como texto.

    'confirmar' es la función que me pregunta sí o no (la pone main.py), y
    'mostrar' la que me enseña un texto en pantalla. 'peticion' es lo que he
    escrito en este turno.
    Si la herramienta es peligrosa y no la confirmo, NO se ejecuta. Si no hay
    forma de preguntarme (confirmar es None), tampoco: ante la duda, no se hace.

    Si algo sale mal, no rompemos el programa: devolvemos el error como texto
    para que el modelo se lo pueda explicar al usuario.
    """
    global _confirmar_actual, _mostrar_actual, _peticion_actual
    _confirmar_actual = confirmar
    _mostrar_actual = mostrar
    _peticion_actual = peticion[:300]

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
    abrir_archivo,
    agenda,
    apps,
    archivos,
    calculadora,
    cambiar_idioma,
    cerrar,
    control,
    conversiones,
    media,
    memoria,
    notes,
    portapapeles,
    rag,
    reminders,
    spotify,
    system,
    weather,
    web,
)
