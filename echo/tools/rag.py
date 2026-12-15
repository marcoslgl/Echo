"""Searching inside the user's documents (RAG). The engine is in echo/documents.py."""

from echo import documents
from echo.language import t
from echo.tools import tool


@tool
def search_documents(question: str) -> str:
    """Searches the user's documents (notes, guides, assignments, PDFs and Word files from their classes...) for the fragments that answer a question. Use it when they ask about something from their classes (also their class timetable or exam dates), their notes or "my documents", or about something that can only be in their files, even if they don't say which file.

    Args:
        question: The question with clear keywords, for example "HDFS commands from class 5".
    """
    try:
        fragments = documents.search(question)
    except Exception as error:  # noqa: BLE001 (Ollama closed, broken index...: reported, not broken)
        return t("rag.failed", error=error)
    if not fragments:
        return t("rag.nothing")
    blocks = [
        f"[{i}] {t('rag.source')}: {f.path}\n{f.text}"
        for i, f in enumerate(fragments, 1)
    ]
    return f"{t('rag.header')}\n\n" + "\n\n".join(blocks) + f"\n\n{t('rag.footer')}"
