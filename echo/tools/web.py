"""Tools to search the internet with DuckDuckGo (free and without an API key)."""

import re
import time
from datetime import datetime

from ddgs import DDGS
from ddgs.exceptions import DDGSException

from echo.dates import now
from echo.language import current, t
from echo.tools import tool

# How many results the model gets. More results = more context to summarise,
# but also slower answers.
MAX_RESULTS = 5

# DuckDuckGo sometimes fails ("No results found") and works the next time.
RETRIES = 3

# DuckDuckGo region for each language.
REGIONS = {"es": "es-es", "en": "uk-en"}

# "el último mundial", "the current president"...: without a year, the search
# returns mostly old pages. The current year is added to them.
RECENT = re.compile(
    r"\b(ultim[oa]s?|últim[oa]s?|actual(es)?|reciente(s)?|latest|last|current|recent)\b",
    re.IGNORECASE,
)


def _search(kind: str, query: str) -> list[dict] | None:
    """DuckDuckGo results ("text" or "news"), retrying if it fails.
    None if it didn't answer (not the same as "there's nothing")."""
    for attempt in range(RETRIES):
        try:
            return getattr(DDGS(), kind)(
                query, region=REGIONS.get(current(), "es-es"), max_results=MAX_RESULTS
            )
        except DDGSException:
            time.sleep(1 + attempt)
    return None


def _with_year(query: str) -> str:
    """'ganador último mundial' -> 'ganador último mundial 2026'."""
    if RECENT.search(query) and not re.search(r"\b20\d\d\b", query):
        return f"{query} {now().year}"
    return query


@tool
def web_search(query: str) -> str:
    """Searches the internet and returns the first results. Use it for specific facts (who won something, how tall something is, when something was...), for anything that may have changed since 2024 ("the latest", "the current") or anything you don't know for sure. Answer with the specific facts you find; don't send the user to look at the links.

    Args:
        query: What to search for, with clear keywords. For example: Eiffel tower height
    """
    query = _with_year(query)
    results = _search("text", query)
    if results is None:
        return t("web.failed")
    if not results:
        return t("web.nothing", query=query)

    # A block of text per result, which is what the model will read.
    blocks = [
        f"{i}. {r.get('title', '')}\n{r.get('body', '')}\n{t('web.source')}: {r.get('href', '')}"
        for i, r in enumerate(results, start=1)
    ]
    return "\n\n".join(blocks)


@tool
def search_news(topic: str) -> str:
    """Searches recent news about a topic (with date and outlet). Use it only to know the general news on a topic: what happened today or these days. For a specific fact use web_search. Tell the most relevant in two or three sentences, without lists.

    Args:
        topic: The topic of the news. For example: artificial intelligence
    """
    news = _search("news", topic)
    if news is None:
        return t("web.news_failed")
    if not news:
        return t("web.no_news", topic=topic)

    blocks = []
    for i, n in enumerate(news, start=1):
        # The date comes as "2026-09-29T06:29:00+00:00"; it's left as "29/09/2026".
        try:
            day = datetime.fromisoformat(n["date"]).strftime("%d/%m/%Y")
        except (KeyError, ValueError):
            day = t("web.unknown_date")
        blocks.append(
            f"{i}. {n.get('title', '')} ({n.get('source', '')}, {day})\n{n.get('body', '')}"
        )
    return "\n\n".join(blocks)
