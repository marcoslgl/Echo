"""Punto de entrada de Echo.

Fase 1: chat por texto en la terminal. Escribes, Echo responde.
Ejecutar con:  python main.py
"""

from ollama import ResponseError

from echo.brain import Cerebro
from echo.config import cargar_config
from echo.notificar import notificar
from echo.tools.control import apagar
from echo.tools.reminders import iniciar_avisos

AYUDA = "Escribe tu mensaje. Comandos: /olvidar (empezar de cero), /salir."


def mostrar_herramienta(nombre: str, argumentos: dict) -> None:
    """Muestra en pantalla qué herramienta usa Echo (útil para aprender y depurar)."""
    print(f"[herramienta: {nombre} {argumentos or ''}] ", end="", flush=True)


def preguntar_si_no(pregunta: str) -> bool:
    """Me pregunta sí o no en la terminal antes de una acción peligrosa."""
    try:
        respuesta = input(f"\n>>> {pregunta} (s/n): ")
    except (KeyboardInterrupt, EOFError):
        return False  # ante la duda, no
    return respuesta.strip().lower() in ("s", "si", "sí", "vale", "ok")


def avisar(texto: str) -> None:
    """Avisa de un recordatorio o temporizador: en el chat, con sonido y con
    una notificación de Windows (por si la ventana de Echo está minimizada)."""
    print(f"\n\n*** AVISO: {texto} ***\n\nTú: ", end="", flush=True)
    notificar("Echo", texto)


def main() -> None:
    config = cargar_config()
    # Ver qué herramienta usa Echo solo si lo activo en la configuración.
    aviso = mostrar_herramienta if config.get("mostrar_herramientas") else None
    cerebro = Cerebro(
        config,
        al_usar_herramienta=aviso,
        confirmar=preguntar_si_no,
    )

    print(f"Echo listo (modelo {cerebro.modelo}). {AYUDA}\n")

    # Hilo en segundo plano que avisa de recordatorios y temporizadores.
    iniciar_avisos(avisar)

    while True:
        try:
            texto = input("Tú: ").strip()
        except (KeyboardInterrupt, EOFError):
            # Ctrl+C o Ctrl+Z en la pregunta: salimos sin mostrar errores.
            break

        if not texto:
            continue
        if texto.lower() in ("/salir", "salir"):
            break
        if texto.lower() == "/olvidar":
            cerebro.olvidar()
            print("(Conversación borrada)\n")
            continue

        print("Echo: ", end="", flush=True)
        try:
            for trozo in cerebro.pensar(texto):
                # flush=True: mostrar cada trozo al momento, sin esperar
                print(trozo, end="", flush=True)
            print("\n")
        except ConnectionError:
            print(
                "\n[No puedo hablar con Ollama. ¿Está abierto? Mira el icono junto al reloj.]\n"
            )
        except ResponseError as error:
            print(f"\n[Ollama ha devuelto un error: {error.error}]\n")
        except KeyboardInterrupt:
            # Ctrl+C mientras responde: cortamos la respuesta y seguimos.
            print("\n[Respuesta interrumpida]\n")

        # "Apágate" confirmado: salir después de despedirse.
        if apagar.is_set():
            break

    print("\nHasta luego.")


if __name__ == "__main__":
    main()
