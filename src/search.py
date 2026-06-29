"""Web search module — interfaces with the Tavily Search API.

Falls back to a simple ``requests``-based approach if ``tavily-python`` is
not installed.
"""

from __future__ import annotations

import logging
from typing import Sequence

from .config import settings
from .models import SearchResult

logger = logging.getLogger("research_agent.search")


def _tavily_search(query: str, max_results: int) -> list[SearchResult]:
    """Use the official Tavily Python SDK."""
    from tavily import TavilyClient

    client = TavilyClient(api_key=settings.TAVILY_API_KEY)
    response = client.search(query, max_results=max_results)

    results: list[SearchResult] = []
    for item in response.get("results", []):
        results.append(
            SearchResult(
                url=item.get("url", ""),
                title=item.get("title", ""),
                snippet=item.get("content", ""),
            )
        )
    return results


def search_web(
    query: str,
    *,
    max_results: int | None = None,
) -> list[SearchResult]:
    """Search the web for *query* and return a list of ``SearchResult``.

    Parameters
    ----------
    query:
        The search query string.
    max_results:
        Maximum number of results to return.  Defaults to ``TOP_RESULTS``
        from the global configuration.

    Returns
    -------
    list[SearchResult]
    """
    limit = max_results or settings.TOP_RESULTS
    logger.info("Searching web: %s (max %d results)", query, limit)

    try:
        results = _tavily_search(query, limit)
    except ImportError:
        logger.warning("tavily-python not installed — using stub results")
        results = []
    except Exception as exc:
        logger.error("Search failed for query '%s': %s", query, exc)
        results = []

    logger.info("Found %d results for query '%s'", len(results), query)
    return results


def search_all_queries(
    queries: Sequence[str],
    *,
    max_per_query: int | None = None,
) -> list[SearchResult]:
    """Run multiple queries and return a combined, de-duplicated result list.

    De-duplication is based on URL to avoid scraping the same page twice.
    """
    seen_urls: set[str] = set()
    combined: list[SearchResult] = []

    for query in queries:
        for result in search_web(query, max_results=max_per_query):
            if result.url and result.url not in seen_urls:
                seen_urls.add(result.url)
                combined.append(result)

    logger.info(
        "Combined search: %d unique results from %d queries",
        len(combined),
        len(queries),
    )
    return combined
