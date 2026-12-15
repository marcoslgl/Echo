"""Echo's brain: talks to the Ollama model, remembers the conversation and uses
tools when it needs them."""

import re
from collections.abc import Callable, Iterator
from contextlib import suppress

import httpx  # comes with the ollama library (it uses it to talk to the server)
from ollama import Client, Message

from echo.language import t
from echo.tools import HERRAMIENTAS, ejecutar
from echo.tools.system import fecha_de_hoy

# How many times in a row the model can ask for tools in a single answer.
# Stops it from looping, calling tools forever.
MAX_TOOL_ROUNDS = 5

# Emojis and pictographs (faces, objects, weather, flags...) and the invisible
# pieces that combine them (U+FE0F, U+200D). Although the personality says not
# to use them, Qwen3 ignores it: the code removes them. It leaves °, €, · and
# arrows alone, and the icons the console draws (📎, ⏰) never pass through here.
# In r"..." the codes are read by the regular expression and show as they are in
# the code. It skips \U00002713 to \U00002718: ✓ ✔ ✕ ✖ ✗ are fine in a list.
EMOJIS = re.compile(
    r"[\U0001F000-\U0001FAFF\U00002600-\U00002712\U00002719-\U000027BF\U00002B00-\U00002BFF\U00002300-\U000023FF\U0000FE0F\U0000200D]"
)


def _without_emojis(text: str) -> str:
    return EMOJIS.sub("", text)


def _characters(messages: list) -> int:
    """How much text some messages take (about 3.5 characters per token)."""
    return sum(len(m["content"] or "") for m in messages)


class Brain:
    """Keeps the conversation with the language model."""

    def __init__(
        self,
        config: dict,
        on_tool: Callable[[str, dict], None] | None = None,
        confirm: Callable[[str], bool] | None = None,
        show: Callable[[str, str], None] | None = None,
        notes: Callable[[str], tuple[str | None, tuple | None]] | None = None,
    ):
        settings = config["brain"]
        self.model = settings["model"]
        self.history_max = settings.get("history_max", 20)
        self.history_chars = settings.get("history_chars", 7000)
        self.context = settings.get("context", 8192)
        self.client = Client(host=settings["host"])

        # Optional function to say when a tool is used (main.py shows it).
        self.on_tool = on_tool

        # Function that asks the user yes/no before a dangerous action. Without
        # it, dangerous actions are never run.
        self.confirm = confirm

        # Function that shows the user a text as it is (e.g. what they copied).
        self.show = show

        # Without a configured name, Echo says "el usuario" (or "the user"):
        # decided on every request, in the current language.
        self.configured_name = config.get("user", {}).get("name") or ""

        # Function that gives a note for the model about the user's message:
        # what Echo remembers from other conversations that is relevant
        # (echo/memory.py; main.py sets it). The brain knows nothing about
        # memory: it just attaches the note.
        self.notes = notes

        # History: list of messages (the user's, Echo's and tool results).
        self.history: list[dict | Message] = []

    @property
    def name(self) -> str:
        """The user's name (or "el usuario" / "the user", by language)."""
        return self.configured_name or t("brain.the_user")

    @property
    def system_prompt(self) -> str:
        """The personality in the current language, with the user's name."""
        return t("brain.personality", name=self.name)

    def _messages_for_the_model(self, note: str | None = None) -> list:
        """The personality + the latest messages of the history (+ the note from
        notes(), next to the user's last message).

        The cut always starts at a user message, so a tool result is never left
        without the question that caused it.
        """
        recent = self.history[-self.history_max :]
        while recent and recent[0]["role"] != "user":
            recent = recent[1:]

        # Cut by size: if the messages take too much (e.g. after reading a
        # file), whole turns are removed from the start. Otherwise Ollama would
        # cut from the start by itself... taking the personality with it! The
        # current turn (from the user's last message) is never removed.
        while _characters(recent) > self.history_chars:
            following = next(
                (i for i, m in enumerate(recent) if i > 0 and m["role"] == "user"),
                None,
            )
            if following is None:
                break  # only the current turn is left
            recent = recent[following:]

        # Today's date, so the model knows what day it lives in (otherwise it
        # thinks it's the year of its training data). Only the date: the exact
        # time comes from the obtener_fecha_hora tool. And that what it knows
        # from memory is older: recent things must be searched for.
        # The personality in the CURRENT language: if it changes halfway through
        # an answer (cambiar_idioma tool), the next round already uses it.
        system = f"{self.system_prompt}\n{fecha_de_hoy()}. {t('brain.date_reminder')}"
        messages = [{"role": "system", "content": system}, *recent]

        # The note goes with the user's last message, not in the personality:
        # Ollama reuses the start of the prompt (~6000 tokens) if it doesn't
        # change, and the note changes with every message. A separate "system"
        # message doesn't work: Qwen3's template in Ollama moves every system
        # message to the start. It's added to the copy that is sent; the
        # history doesn't change.
        if note:
            last = max(i for i, m in enumerate(messages) if m["role"] == "user")
            mine = messages[last]["content"]
            messages[last] = {
                "role": "user",
                "content": f"{mine}\n\n"
                + t("brain.internal_note", name=self.name, note=note),
            }
        return messages

    def think(self, text: str) -> Iterator[str]:
        """Sends the user's message to the model and returns the answer in pieces.

        It's a generator: it yields the answer as the model writes it. If the
        model asks for tools, it runs them and asks the model again.
        """
        # To undo everything if something fails halfway.
        start = len(self.history)
        self.history.append({"role": "user", "content": text})

        # The note from notes() (what Echo remembers that is relevant...): once
        # per message. If it fails (Ollama still loading...), carry on without.
        # It returns the note's text and, if the code already did something by
        # itself (saving a "recuerda que..."), which tool it would have used:
        # (name, arguments, result).
        note = done = None
        if self.notes:
            with suppress(Exception):
                note, done = self.notes(text[:2000])
        if done:
            # Written into the history as if the model had called it. Otherwise
            # it sees turns where it answered without tools and copies them:
            # after two "recuerda que", it answered the weather from memory.
            name, arguments, result = done
            call = Message.ToolCall(
                function=Message.ToolCall.Function(name=name, arguments=arguments)
            )
            self.history += [
                Message(role="assistant", content="", tool_calls=[call]),
                {"role": "tool", "content": result, "tool_name": name},
            ]

        try:
            for _ in range(MAX_TOOL_ROUNDS):
                answer = ""
                calls = []  # tools the model asks for in this round

                pieces = self.client.chat(
                    model=self.model,
                    messages=self._messages_for_the_model(note),
                    tools=list(HERRAMIENTAS.values()),
                    stream=True,  # receive the answer bit by bit
                    think=False,  # no "thinking out loud": it answers faster
                    # Working memory: if it fills up, Ollama cuts from the start
                    # and Echo's personality would be lost.
                    options={"num_ctx": self.context},
                )
                for piece in pieces:
                    if piece.message.content:
                        # No emojis in the history either: if it sees its old
                        # ones, it keeps using them.
                        clean = _without_emojis(piece.message.content)
                        answer += clean
                        yield clean
                    if piece.message.tool_calls:
                        calls += piece.message.tool_calls

                # Keep what the model said/asked for.
                self.history.append(
                    Message(role="assistant", content=answer, tool_calls=calls or None)
                )

                # No tools asked for: that's the final answer.
                if not calls:
                    return

                # Run every tool and give the model the result.
                for call in calls:
                    name = call.function.name
                    arguments = dict(call.function.arguments or {})
                    if self.on_tool:
                        self.on_tool(name, arguments)
                    result = ejecutar(name, arguments, self.confirm, self.show, text)
                    self.history.append(
                        {"role": "tool", "content": result, "tool_name": name}
                    )

            yield t("brain.too_many_tools")
        except httpx.ConnectError:
            # Ollama is closed. With stream=True the ollama library doesn't turn
            # this error into ConnectionError (without stream it does): it's done
            # here so main.py shows the "Is Ollama open?" message.
            del self.history[start:]
            raise ConnectionError("Ollama isn't answering") from None
        except BaseException:
            # If something fails (Ollama closed, Ctrl+C...), undo this question
            # so the history isn't left halfway.
            del self.history[start:]
            raise

    def forget(self) -> None:
        """Clears the conversation and starts over."""
        self.history.clear()

    def preload(self) -> None:
        """Loads the model on the graphics card without asking it anything.

        The first load takes about 15 s: this way it happens while the user is
        typing, not when the first question is sent. With the same num_ctx as
        think(): otherwise Ollama would load it again with the new context.
        """
        self.client.generate(model=self.model, options={"num_ctx": self.context})

    def unload(self) -> None:
        """Asks Ollama to take the model out of memory now (keep_alive=0).

        Otherwise Ollama keeps it loaded for 5 minutes on the graphics card.
        """
        # suppress: if Ollama doesn't answer on exit, never mind; no error shown.
        with suppress(Exception):
            self.client.generate(model=self.model, keep_alive=0)
