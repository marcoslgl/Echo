"""Remembering facts about the user between sessions, and forgetting them.
The engine is in echo/memory.py."""

from echo import memory
from echo.language import t
from echo.tools import ask_user, asks_for_several, cancelled, is_yes, tool

# Below this, the memory has nothing to do with what the user wants forgotten.
FORGET_THRESHOLD = 0.45


@tool
def remember(fact: str) -> str:
    """Saves a fact about the user forever, to use it in other conversations. Use it when they ask for it ("remember that...", "don't forget that...") and when they correct something you remembered. For appointments or tasks with a date use the calendar or the reminders, not this.

    Args:
        fact: The fact with their words, adding nothing, for example "Prefers short answers" or "Their club trains on Tuesdays".
    """
    fact = (fact or "").strip()
    if not fact:
        return t("memory_tool.missing")
    try:
        # If it looks like something already remembered, save() asks whether to replace it.
        return memory.save(fact, ask_user)
    except Exception as error:  # noqa: BLE001 (Ollama closed...: reported, not broken)
        return t("memory_tool.save_failed", error=error)


@tool
def forget(text: str, all: bool = False) -> str:
    """Deletes from memory one or several facts saved with remember. Use it when they say "forget that...", "forget about...". Call it directly, without asking first: the tool itself asks the user for confirmation.

    Args:
        text: What the thing to forget is about, for example "padel".
        all: true if they want several forgotten ("forget everything about padel"); otherwise false.
    """
    try:
        found = [
            m for score, m in memory.search(text, count=5) if score >= FORGET_THRESHOLD
        ]
    except Exception as error:  # noqa: BLE001
        return t("memory_tool.search_failed", error=error)
    if not found:
        return t("memory_tool.nothing", text=text)
    if not (is_yes(all) or asks_for_several()):
        found = found[:1]  # the most similar one

    listed = "; ".join(f"«{m.text}»" for m in found)
    if not ask_user(t("memory_tool.question", list=listed)):
        return cancelled()
    memory.delete([m.id for m in found])
    return t("memory_tool.forgotten", list=listed)
