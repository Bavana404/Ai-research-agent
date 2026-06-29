"""Source summarizer — generates concise summaries of scraped articles.

Each source is summarized independently so that the synthesizer can later
compare and merge them.
"""

from __future__ import annotations

import logging

from .config import settings
from .llm import chat
from .models import ScrapedPage, SourceSummary
from .utils import truncate

logger = logging.getLogger("research_agent.summarizer")

_SYSTEM_PROMPT = """\
You are a concise summarisation expert. Summarise the given article in at
most {max_words} words. Focus on:
- The main argument or finding
- Key evidence and data points
- Any conclusions or implications

Write in plain English without bullet points. Do not include opinions —
only what the article states.
"""

_MAX_INPUT_CHARS = 12000


def summarize_source(page: ScrapedPage) -> SourceSummary:
    """Generate a concise summary for a single scraped page.

    Parameters
    ----------
    page:
        A successfully scraped ``ScrapedPage``.

    Returns
    -------
    SourceSummary
    """
    if not page.success or not page.content:
        logger.warning("Skipping summary for failed/empty page: %s", page.url)
        return SourceSummary(
            url=page.url,
            title=page.title,
            summary="[Content unavailable]",
        )

    logger.info("Summarizing source: %s", page.url)
    content = page.content[:_MAX_INPUT_CHARS]
    system = _SYSTEM_PROMPT.format(max_words=settings.MAX_SUMMARY_LENGTH)

    messages: list[dict[str, str]] = [
        {"role": "system", "content": system},
        {
            "role": "user",
            "content": f"Title: {page.title}\n\nContent:\n{content}",
        },
    ]

    summary_text = chat(messages)
    summary_text = truncate(summary_text, settings.MAX_SUMMARY_LENGTH)

    result = SourceSummary(
        url=page.url,
        title=page.title,
        summary=summary_text,
        word_count=len(summary_text.split()),
    )
    logger.info("Summarized %s — %d words", page.url, result.word_count)
    return result


def summarize_all(pages: list[ScrapedPage]) -> list[SourceSummary]:
    """Summarize a list of scraped pages sequentially."""
    summaries: list[SourceSummary] = []
    for page in pages:
        summary = summarize_source(page)
        summaries.append(summary)
    return summaries
