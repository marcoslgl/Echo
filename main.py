"""Punto de entrada de Echo: el chat en la terminal.

Lo que escribo empezando por "/" es un comando (lo ejecuta el código al
momento); lo demás va al cerebro, que responde y usa herramientas.
Ejecutar con:  python main.py
"""

import traceback

from ollama import ResponseError
from prompt_toolkit.completion import merge_completers

from echo.adjuntos import CompletadorArchivos, ErrorAdjunto, expandir
from echo.brain import Cerebro
from echo.comandos import CompletadorComandos, Contexto, ejecutar_comando
from echo.config import RAIZ, cargar_config
from echo.consola import Consola
from echo.fechas import ahora
from echo.notificar import notificar
from echo.tools.agenda import resumen_proximo_evento
from echo.tools.control import apagar
from echo.tools.reminders import iniciar_avisos, resumen_pendientes
from echo.tools.system import fecha_de_hoy


def registrar_error(texto: str) -> None:
    """Guarda el error completo en logs/errores.log (no se sube a git) para
    poder ver qué pasó aunque la ventana ya no esté."""
    archivo = RAIZ / "logs" / "errores.log"
    archivo.parent.mkdir(exist_ok=True)
    with archivo.open("a", encoding="utf-8") as f:
        f.write(f"\n=== {ahora():%Y-%m-%d %H:%M:%S} · al escribir: {texto}\n")
        f.write(traceback.format_exc())


def saludo(nombre: str) -> str:
    """'Buenas tardes, Ana.' según la hora."""
    hora = ahora().hour
    if 6 <= hora < 14:
        momento = "Buenos días"
    elif 14 <= hora < 21:
        momento = "Buenas tardes"
    else:
        momento = "Buenas noches"
    return f"{momento}, {nombre}." if nombre else f"{momento}."


def main() -> None:
    config = cargar_config()
    modelo = config["cerebro"]["modelo"]

    # La barra de abajo: modelo, avisos pendientes, próximo evento y /help.
    def barra() -> str:
        return (
            f"{modelo}  │  ⏰ {resumen_pendientes()}  │  "
            f"📅 {resumen_proximo_evento()}  │  /help"
        )

    # Tab completa comandos (/...) y rutas de archivos (@...).
    completador = merge_completers([CompletadorComandos(), CompletadorArchivos()])
    consola = Consola(config, completador=completador, barra=barra)
    cerebro = Cerebro(
        config,
        al_usar_herramienta=consola.usando_herramienta,
        confirmar=consola.confirmar,
        mostrar=consola.contenido,
    )
    contexto = Contexto(consola, cerebro, config)

    def avisar(texto: str) -> None:
        """Un recordatorio que salta: en la consola, con sonido y con una
        notificación de Windows (por si la ventana está minimizada)."""
        consola.aviso(texto)
        notificar("Echo", texto)

    # Hilo en segundo plano que avisa de recordatorios y temporizadores.
    # Va antes de la bienvenida para que la barra ya sepa cuántos hay.
    iniciar_avisos(avisar)

    nombre = config.get("usuario", {}).get("nombre", "")
    consola.bienvenida(
        modelo, saludo(nombre), f"{fecha_de_hoy()} · {resumen_pendientes()}"
    )

    while True:
        try:
            texto = consola.leer()
        except (KeyboardInterrupt, EOFError):
            break  # Ctrl+C con la línea vacía o Ctrl+D: salir

        if not texto:
            continue

        try:
            if texto.startswith("/") or texto.lower() in ("salir", "exit"):
                orden = texto if texto.startswith("/") else "/exit"
                if ejecutar_comando(orden, contexto):
                    break
                continue

            # Archivos adjuntos con @: se leen y se pegan al mensaje.
            try:
                mensaje, adjuntos = expandir(texto)
            except ErrorAdjunto as error:
                consola.error(str(error))
                consola.info(
                    "No he enviado el mensaje. Corrige el @ y vuelve a probar."
                )
                continue
            for adjunto in adjuntos:
                consola.info(f"📎 {adjunto}")

            # La respuesta llega a trozos; la juntamos y se muestra entera
            # en un panel, ya con formato (markdown, tablas...).
            with consola.pensando():
                respuesta = "".join(cerebro.pensar(mensaje))
            consola.respuesta(respuesta)
        except ConnectionError:
            consola.error(
                "No puedo hablar con Ollama. ¿Está abierto? Mira el icono junto al reloj."
            )
        except ResponseError as error:
            consola.error(f"Ollama ha devuelto un error: {error.error}")
        except KeyboardInterrupt:
            consola.info("Respuesta interrumpida.")
        except Exception as error:  # noqa: BLE001 (a propósito: un fallo no debe cerrar Echo)
            # Cualquier otro fallo: avisamos, guardamos el detalle y seguimos.
            registrar_error(texto)
            consola.error(f"Algo ha fallado: {error}")
            consola.info("Echo sigue funcionando. El detalle está en logs/errores.log.")

        # "Apágate" confirmado: salir después de despedirse.
        if apagar.is_set():
            break

    # Liberar la tarjeta gráfica al momento, sin esperar los 5 minutos de Ollama.
    cerebro.descargar()
    consola.info("Hasta luego.")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 (a propósito: que la ventana no se cierre sin explicar nada)
        # Fallo grave (por ejemplo al arrancar): lo mostramos y esperamos,
        # porque si Echo se abrió con el acceso directo, la ventana se cerraría
        # al momento y no se vería el error.
        registrar_error("(al arrancar o fuera del chat)")
        traceback.print_exc()
        input(
            "\nEcho se ha cerrado por un error (guardado en logs/errores.log). Pulsa Intro."
        )
