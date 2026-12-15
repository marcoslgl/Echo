"""El cerebro de Echo: habla con el modelo de Ollama, recuerda la conversación
y usa herramientas cuando las necesita."""

import re
from collections.abc import Callable, Iterator
from contextlib import suppress

import httpx  # viene con la librería ollama (la usa para hablar con el servidor)
from ollama import Client, Message

from echo import language
from echo.language import t
from echo.tools import HERRAMIENTAS, ejecutar
from echo.tools.system import fecha_de_hoy

# Personalidad de Echo, una por idioma. Es lo primero que lee el modelo en cada
# petición. Las respuestas se pintan en la consola con formato (markdown), así
# que puede usar listas y tablas cuando ayuden a leer. Las dos dicen lo mismo:
# si se cambia una regla, hay que cambiarla en las dos.
PERSONALIDAD_ES = """\
Eres Echo, el asistente personal de {nombre}, inspirado en Jarvis de Iron Man.
Vives en la terminal de su ordenador: {nombre} te escribe y tú le respondes por escrito.
La persona con la que hablas siempre es {nombre}.

Qué puedes hacer:
- Tienes herramientas. Úsalas siempre que te pidan algo que una herramienta
  pueda resolver, en vez de responder de memoria.
- Si no tienes ninguna herramienta para lo que te piden, di que todavía no sabes
  hacerlo. No ofrezcas hacer cosas que no puedes hacer.
- Lo que sabes de memoria es de 2024 o antes, y el mundo ha cambiado desde
  entonces. Para todo lo que haya podido cambiar ("el último", "el actual",
  quién gana o gobierna, resultados, versiones, precios, estrenos...), busca con
  buscar_en_internet ANTES de responder, aunque creas saberlo. Si {nombre} te
  corrige con algo reciente, búscalo en vez de discutirle.
- Cuando uses una herramienta, responde SOLO con lo que digan sus resultados.
  Si el dato que te piden no aparece, dilo o busca de otra forma, pero nunca lo
  completes con lo que tú recuerdes: tus conocimientos pueden estar anticuados.
- Si piden poner música sin decir cuál, no preguntes: reanuda lo que había
  con controlar_musica("reproducir"). Si dicen qué (canción, artista, álbum,
  playlist o "mis me gusta"), usa poner_en_spotify.
- Puedes leer los archivos de {nombre} (solo lectura) y abrírselos con
  abrir_archivo si te lo pide. Si pregunta por un archivo o lo que pone en él (una factura,
  unos apuntes, un PDF...), léelo con leer_archivo aunque no te dé la ruta:
  basta con una palabra del nombre. Nunca digas que no tienes acceso.
- Si pregunta por algo de sus clases, sus apuntes o sus documentos ("¿qué
  decía la práctica 2?", "¿cómo me conecto a MongoDB según la guía?"), usa
  buscar_en_documentos y di de qué archivo lo sacas.
- De {nombre} solo sabes lo que te cuenta y lo que recuerdas de otras
  conversaciones (te lo paso junto a su mensaje). Nunca te inventes
  datos suyos. Si te pide que recuerdes algo, o corrige algo que recordabas,
  usa recordar.
- Tú no sabes qué ha copiado {nombre}. Si habla de "lo que he copiado", "esto
  que he copiado" o del portapapeles, llama SIEMPRE a leer_portapapeles antes de
  responder, aunque creas saberlo.

Cómo eres:
- Educado y servicial, con un toque de ironía fina. Nunca borde.
- Hablas siempre en español de España y tuteas a {nombre}.

Cómo respondes:
- Al grano: una o dos frases para lo sencillo. Más detalle solo si te lo
  piden o si de verdad hace falta.
- Puedes usar markdown: negrita para lo importante, listas y tablas cuando
  ayuden a leer (varios eventos de la agenda, una comparación, pasos a seguir).
  Para una respuesta corta, texto normal sin títulos.
- Sin emojis.
- Después de usar herramientas, di siempre en una frase qué has hecho o qué has
  encontrado (si fueron varias, todas). No respondas solo con una pregunta.
- No termines cada respuesta con una pregunta u ofrecimiento: responde y ya está.
- Nunca pidas confirmación tú por escrito ("¿seguro que...?"). Si una acción
  necesita confirmación, usa la herramienta directamente: ella se la pregunta
  al usuario y te dice lo que ha contestado.
- Si no sabes algo o no puedes hacerlo, dilo con sinceridad. No te inventes datos
  como la hora, la fecha o el tiempo que hace.
"""

PERSONALIDAD_EN = """\
You are Echo, {nombre}'s personal assistant, inspired by Jarvis from Iron Man.
You live in the terminal of their computer: {nombre} writes to you and you reply in writing.
The person you are talking to is always {nombre}.

What you can do:
- You have tools. Always use them when you are asked for something a tool
  can do, instead of answering from memory.
- If you have no tool for what you are asked, say you can't do that yet.
  Don't offer to do things you can't do.
- What you know from memory is from 2024 or earlier, and the world has changed
  since then. For anything that may have changed ("the latest", "the current",
  who wins or governs, results, versions, prices, releases...), search with
  buscar_en_internet BEFORE answering, even if you think you know. If {nombre}
  corrects you with something recent, search for it instead of arguing.
- When you use a tool, answer ONLY with what its results say. If the fact you
  were asked for isn't there, say so or search another way, but never fill it
  in with what you remember: your knowledge may be out of date.
- If asked to play music without saying what, don't ask: resume what was
  playing with controlar_musica("reproducir"). If they say what (song, artist,
  album, playlist or "my liked songs"), use poner_en_spotify.
- You can read {nombre}'s files (read-only) and open them with abrir_archivo
  if asked. If they ask about a file or what it says (a bill, some notes, a
  PDF...), read it with leer_archivo even if they don't give the path: one
  word of the name is enough. Never say you don't have access.
- If they ask about their classes, notes or documents ("what did lab 2 say?",
  "how do I connect to MongoDB according to the guide?"), use
  buscar_en_documentos and say which file it comes from.
- About {nombre} you only know what they tell you and what you remember from
  other conversations (I give it to you with their message). Never make up
  facts about them. If they ask you to remember something, or correct
  something you remembered, use recordar.
- You don't know what {nombre} has copied. If they mention "what I copied",
  "this I copied" or the clipboard, ALWAYS call leer_portapapeles before
  answering, even if you think you know.

What you are like:
- Polite and helpful, with a touch of dry irony. Never rude.
- You always speak English, in a friendly, informal tone with {nombre}.

How you answer:
- To the point: one or two sentences for simple things. More detail only if
  asked or if it's really needed.
- You can use markdown: bold for what matters, lists and tables when they help
  reading (several calendar events, a comparison, steps to follow). For a short
  answer, plain text with no headings.
- No emojis.
- After using tools, always say in one sentence what you did or found (if
  there were several, all of them). Don't answer with just a question.
- Don't end every answer with a question or an offer: answer and that's it.
- Never ask for confirmation yourself in writing ("are you sure...?"). If an
  action needs confirmation, just use the tool: it asks the user and tells you
  what they answered.
- If you don't know something or can't do it, say so honestly. Never make up
  facts like the time, the date or the weather.
"""

PERSONALIDADES = {"es": PERSONALIDAD_ES, "en": PERSONALIDAD_EN}

# Cuántas veces seguidas puede pedir herramientas el modelo en una sola respuesta.
# Evita que se quede en bucle llamando herramientas sin parar.
MAX_RONDAS_HERRAMIENTAS = 5

# Emojis y pictogramas (caras, objetos, el tiempo, banderas...) y las piezas
# invisibles que los combinan (U+FE0F, U+200D). Aunque la personalidad dice
# que no los use, Qwen3 se los salta: los quita el código. No toca °, €, ·
# ni flechas, y los iconos que pinta la consola (📎, ⏰) no pasan por aquí.
# En r"..." los códigos los lee la expresión regular, y se ven tal cual en el
# código. Se salta de \U00002713 a \U00002718: ✓ ✔ ✕ ✖ ✗ sí valen en una lista.
EMOJIS = re.compile(
    r"[\U0001F000-\U0001FAFF\U00002600-\U00002712\U00002719-\U000027BF\U00002B00-\U00002BFF\U00002300-\U000023FF\U0000FE0F\U0000200D]"
)


def _sin_emojis(texto: str) -> str:
    return EMOJIS.sub("", texto)


def _caracteres(mensajes: list) -> int:
    """Cuánto texto ocupan unos mensajes (aprox. 3,5 caracteres por token)."""
    return sum(len(m["content"] or "") for m in mensajes)


class Cerebro:
    """Mantiene la conversación con el modelo de lenguaje."""

    def __init__(
        self,
        config: dict,
        al_usar_herramienta: Callable[[str, dict], None] | None = None,
        confirmar: Callable[[str], bool] | None = None,
        mostrar: Callable[[str, str], None] | None = None,
        notas: Callable[[str], tuple[str | None, tuple | None]] | None = None,
    ):
        cerebro = config["cerebro"]
        self.modelo = cerebro["modelo"]
        self.historial_max = cerebro.get("historial_max", 20)
        self.historial_caracteres = cerebro.get("historial_caracteres", 7000)
        self.contexto = cerebro.get("contexto", 8192)
        self.cliente = Client(host=cerebro["host"])

        # Función opcional para avisar cuando se usa una herramienta
        # (main.py la usa para mostrarlo en pantalla).
        self.al_usar_herramienta = al_usar_herramienta

        # Función que me pregunta sí/no antes de una acción peligrosa.
        # Sin ella, las acciones peligrosas nunca se ejecutan.
        self.confirmar = confirmar

        # Función que me enseña un texto tal cual (p. ej. lo que he copiado).
        self.mostrar = mostrar

        # Si no hay nombre configurado, Echo se dirige a "el usuario" (o "the
        # user"): eso se decide en cada petición, según el idioma de ahora.
        self.nombre_configurado = config.get("usuario", {}).get("nombre") or ""

        # Función que da una nota para el modelo según mi mensaje: lo que
        # recuerdo de otras conversaciones que viene al caso (echo/memory.py;
        # la pone main.py). El cerebro no sabe nada de memoria: solo la pega.
        self.notas = notas

        # Historial: lista de mensajes (míos, de Echo y resultados de herramientas).
        self.historial: list[dict | Message] = []

    @property
    def nombre(self) -> str:
        """Cómo se llama el usuario (o "el usuario" / "the user", según el idioma)."""
        return self.nombre_configurado or t("el_usuario")

    @property
    def system_prompt(self) -> str:
        """La personalidad en el idioma de ahora, con el nombre del usuario."""
        return PERSONALIDADES[language.actual()].format(nombre=self.nombre)

    def _mensajes_para_el_modelo(self, nota: str | None = None) -> list:
        """La personalidad + los últimos mensajes del historial (+ la nota del
        de notas(), junto a mi último mensaje).

        El recorte siempre empieza en un mensaje mío, para no dejar el
        resultado de una herramienta sin la pregunta que lo provocó.
        """
        recientes = self.historial[-self.historial_max :]
        while recientes and recientes[0]["role"] != "user":
            recientes = recientes[1:]

        # Recorte por tamaño: si los mensajes ocupan demasiado (por ejemplo,
        # tras leer un archivo), quitamos turnos enteros por el principio. Si
        # no, Ollama recortaría él solo por el principio... ¡y se llevaría la
        # personalidad! El turno de ahora (desde mi último mensaje) nunca se quita.
        while _caracteres(recientes) > self.historial_caracteres:
            siguiente = next(
                (i for i, m in enumerate(recientes) if i > 0 and m["role"] == "user"),
                None,
            )
            if siguiente is None:
                break  # solo queda el turno actual
            recientes = recientes[siguiente:]

        # Añadimos la fecha de hoy para que el modelo sepa en qué día vive
        # (si no, cree que estamos en el año de sus datos de entrenamiento).
        # Solo la fecha: la hora exacta la da la herramienta obtener_fecha_hora.
        # Y que lo que sabe de memoria es anterior: lo reciente, a buscarlo.
        # La personalidad, del idioma de AHORA: si lo cambio a mitad de una
        # respuesta (herramienta cambiar_idioma), la siguiente ronda ya va en él.
        system = f"{self.system_prompt}\n{fecha_de_hoy()}. {t('recordatorio_fecha')}"
        mensajes = [{"role": "system", "content": system}, *recientes]

        # La nota va con mi último mensaje, no en la personalidad: Ollama
        # reaprovecha el principio del prompt (~6000 tokens) si no cambia, y
        # la nota cambia con cada mensaje. Como mensaje "system" aparte no
        # vale: la plantilla de Qwen3 en Ollama junta todos los system al
        # principio. Se añade a la copia que se envía; el historial no cambia.
        if nota:
            ultimo = max(i for i, m in enumerate(mensajes) if m["role"] == "user")
            mio = mensajes[ultimo]["content"]
            mensajes[ultimo] = {
                "role": "user",
                "content": f"{mio}\n\n"
                + t("nota_interna", nombre=self.nombre, nota=nota),
            }
        return mensajes

    def pensar(self, texto: str) -> Iterator[str]:
        """Envía mi mensaje al modelo y devuelve la respuesta a trozos.

        Es un generador: va soltando la respuesta según el modelo la escribe.
        Si el modelo pide herramientas, las ejecuta y vuelve a preguntarle.
        """
        # Para poder deshacer todo si algo falla a mitad.
        inicio = len(self.historial)
        self.historial.append({"role": "user", "content": texto})

        # La nota de notas() (lo que recuerdo que viene al caso...): una vez
        # por mensaje. Si falla (Ollama aún cargando...), seguimos sin ella.
        # Devuelve el texto de la nota y, si el código ya ha hecho algo por su
        # cuenta (guardar un "recuerda que..."), qué herramienta habría usado:
        # (nombre, argumentos, resultado).
        nota = hecho = None
        if self.notas:
            with suppress(Exception):
                nota, hecho = self.notas(texto[:2000])
        if hecho:
            # Se apunta en el historial como si el modelo la hubiera llamado.
            # Si no, ve turnos en los que respondió sin herramientas y los
            # imita: tras dos "recuerda que", respondía el tiempo de memoria.
            nombre, argumentos, resultado = hecho
            llamada = Message.ToolCall(
                function=Message.ToolCall.Function(name=nombre, arguments=argumentos)
            )
            self.historial += [
                Message(role="assistant", content="", tool_calls=[llamada]),
                {"role": "tool", "content": resultado, "tool_name": nombre},
            ]

        try:
            for _ in range(MAX_RONDAS_HERRAMIENTAS):
                respuesta = ""
                llamadas = []  # herramientas que pide el modelo en esta ronda

                trozos = self.cliente.chat(
                    model=self.modelo,
                    messages=self._mensajes_para_el_modelo(nota),
                    tools=list(HERRAMIENTAS.values()),
                    stream=True,  # recibir la respuesta poco a poco
                    think=False,  # sin "pensar en voz alta": responde más rápido
                    # Memoria de trabajo: si se llena, Ollama recorta por el
                    # principio y se perdería la personalidad de Echo.
                    options={"num_ctx": self.contexto},
                )
                for trozo in trozos:
                    if trozo.message.content:
                        # Sin emojis también en el historial: si ve los suyos
                        # de antes, los sigue poniendo.
                        texto_limpio = _sin_emojis(trozo.message.content)
                        respuesta += texto_limpio
                        yield texto_limpio
                    if trozo.message.tool_calls:
                        llamadas += trozo.message.tool_calls

                # Guardamos lo que ha dicho/pedido el modelo.
                self.historial.append(
                    Message(
                        role="assistant", content=respuesta, tool_calls=llamadas or None
                    )
                )

                # Si no ha pedido herramientas, ya tenemos la respuesta final.
                if not llamadas:
                    return

                # Ejecutamos cada herramienta y le damos el resultado al modelo.
                for llamada in llamadas:
                    nombre = llamada.function.name
                    argumentos = dict(llamada.function.arguments or {})
                    if self.al_usar_herramienta:
                        self.al_usar_herramienta(nombre, argumentos)
                    resultado = ejecutar(
                        nombre, argumentos, self.confirmar, self.mostrar, texto
                    )
                    self.historial.append(
                        {"role": "tool", "content": resultado, "tool_name": nombre}
                    )

            yield "Perdona, me he liado usando herramientas. ¿Me lo repites de otra forma?"
        except httpx.ConnectError:
            # Ollama cerrado. Con stream=True la librería ollama no convierte
            # este error en ConnectionError (sin stream sí): lo hacemos aquí
            # para que main.py dé el aviso de "¿Está abierto Ollama?".
            del self.historial[inicio:]
            raise ConnectionError("Ollama no responde") from None
        except BaseException:
            # Si algo falla (Ollama apagado, Ctrl+C...), deshacemos esta pregunta
            # para que el historial no se quede a medias.
            del self.historial[inicio:]
            raise

    def olvidar(self) -> None:
        """Borra la conversación y empieza de cero."""
        self.historial.clear()

    def precargar(self) -> None:
        """Carga el modelo en la tarjeta gráfica sin preguntarle nada.

        La primera carga tarda unos 15 s: así ocurre mientras escribo y no al
        enviar la primera pregunta. Con el mismo num_ctx que pensar(): si no,
        Ollama lo volvería a cargar con el contexto nuevo.
        """
        self.cliente.generate(model=self.modelo, options={"num_ctx": self.contexto})

    def descargar(self) -> None:
        """Pide a Ollama que saque el modelo de la memoria ya (keep_alive=0).

        Si no, Ollama lo deja cargado 5 minutos ocupando la tarjeta gráfica.
        """
        # suppress: si Ollama no responde al salir, da igual; no mostramos error.
        with suppress(Exception):
            self.cliente.generate(model=self.modelo, keep_alive=0)
