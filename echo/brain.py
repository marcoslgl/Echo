"""El cerebro de Echo: habla con el modelo de Ollama y recuerda la conversación."""

from collections.abc import Iterator

from ollama import Client

# Personalidad de Echo. Es lo primero que lee el modelo en cada petición.
# Respuestas cortas y sin formato, porque en la Fase 3 se leerán en voz alta.
PERSONALIDAD = """\
Eres Echo, el asistente personal por voz de {nombre}, inspirado en Jarvis de Iron Man.
La persona con la que hablas siempre es {nombre}.

Qué puedes hacer:
- De momento solo conversar. No puedes realizar acciones en el mundo ni en el
  ordenador, así que no ofrezcas hacer cosas que no puedes hacer.

Cómo eres:
- Educado y servicial, con un toque de ironía fina. Nunca borde.
- Hablas siempre en español de España y tuteas a {nombre}.

Cómo respondes:
- Corto: una o dos frases, salvo que te pidan más detalle.
- Tus respuestas se leerán en voz alta, así que nada de listas, tablas,
  emojis, markdown ni símbolos raros. Solo texto natural.
- No termines cada respuesta con una pregunta u ofrecimiento: responde y ya está.
- Si no sabes algo o no puedes hacerlo, dilo con sinceridad. No te inventes datos
  como la hora, la fecha o el tiempo que hace.
"""


class Cerebro:
    """Mantiene la conversación con el modelo de lenguaje."""

    def __init__(self, config: dict):
        cerebro = config["cerebro"]
        self.modelo = cerebro["modelo"]
        self.historial_max = cerebro.get("historial_max", 20)
        self.cliente = Client(host=cerebro["host"])

        # Si no hay nombre configurado, Echo se dirige a "el usuario".
        nombre = config.get("usuario", {}).get("nombre") or "el usuario"
        self.system_prompt = PERSONALIDAD.format(nombre=nombre)

        # Historial: lista de mensajes {"role": "user"/"assistant", "content": ...}
        self.historial: list[dict] = []

    def pensar(self, texto: str) -> Iterator[str]:
        """Envía mi mensaje al modelo y devuelve la respuesta a trozos.

        Es un generador: va soltando la respuesta según el modelo la escribe,
        en vez de esperar a que termine. Así se ve aparecer en pantalla.
        """
        self.historial.append({"role": "user", "content": texto})

        # Lo que recibe el modelo: la personalidad + los últimos mensajes.
        mensajes = [{"role": "system", "content": self.system_prompt}]
        mensajes += self.historial[-self.historial_max :]

        respuesta = ""
        try:
            trozos = self.cliente.chat(
                model=self.modelo,
                messages=mensajes,
                stream=True,  # recibir la respuesta poco a poco
                think=False,  # sin "pensar en voz alta": responde mucho más rápido
            )
            for trozo in trozos:
                texto_trozo = trozo.message.content
                respuesta += texto_trozo
                yield texto_trozo
        except BaseException:
            # Si algo falla (Ollama apagado, Ctrl+C...), quitamos mi mensaje
            # para que el historial no se quede con una pregunta sin respuesta.
            self.historial.pop()
            raise

        # Guardamos la respuesta completa para que la recuerde después.
        self.historial.append({"role": "assistant", "content": respuesta})

    def olvidar(self) -> None:
        """Borra la conversación y empieza de cero."""
        self.historial.clear()
