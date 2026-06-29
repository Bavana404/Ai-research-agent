"""Information extractor — pulls structured facts from scraped articles.

Uses the LLM to identify main ideas, statistics, dates, organisations,
key facts, quotes, and important numbers from article text.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from .llm import chat_json
from .models import ExtractedInfo, ScrapedPage

logger = logging.getLogger("research_agent.extractor")

_SYSTEM_PROMPT = """\
You are an expert information extractor. Given the text of a web article,
extract the following and return a JSON object:

- "main_ideas": list of the 3-5 core ideas (strings)
- "statistics": list of notable statistics or data points (strings)
- "dates": list of specific dates or time references mentioned (strings)
- "organizations": list of companies, institutions, or groups named (strings)
- "key_facts": list of the 3-5 most important factual claims (strings)
- "quotes": list of direct quotes from people (strings)
- "important_numbers": list of other significant numbers (strings)

Return ONLY valid JSON. If a category has nothing, use an empty list.
"""

_MAX_INPUT_CHARS = 12000


def extract_info(page: ScrapedPage) -> ExtractedInfo:
    """Extract structured information from a scraped page.

    Parameters
    ----------
    page:
        A ``ScrapedPage`` that was successfully scraped (``success=True``).

    Returns
    -------
    ExtractedInfo
    """
    if not page.success or not page.content:
        logger.warning("Skipping extraction for failed/empty page: %s", page.url)
        return ExtractedInfo(url=page.url, title=page.title)

    logger.info("Extracting information from: %s", page.url)

    # Truncate very long articles to stay within token limits
    content = page.content[:_MAX_INPUT_CHARS]

    messages: list[dict[str, str]] = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Title: {page.title}\n\nContent:\n{content}",
        },
    ]

    raw: Any = chat_json(messages)
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            raw = {}

    if not isinstance(raw, dict):
        raw = {}

    info = ExtractedInfo(
        url=page.url,
        title=page.title,
        main_ideas=raw.get("main_ideas", []),
        statistics=raw.get("statistics", []),
        dates=raw.get("dates", []),
        organizations=raw.get("organizations", []),
        key_facts=raw.get("key_facts", []),
        quotes=raw.get("quotes", []),
        important_numbers=raw.get("important_numbers", []),
    )

    logger.info(
        "Extracted from %s: %d ideas, %d facts, %d stats",
        page.url,
        len(info.main_ideas),
        len(info.key_facts),
        len(info.statistics),
    )
    return info
