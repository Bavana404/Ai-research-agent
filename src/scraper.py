"""Web scraper — fetches and extracts readable content from URLs.

Uses ``requests`` for HTTP and ``BeautifulSoup4`` for HTML parsing.
"""

from __future__ import annotations

import logging
import re

import requests
from bs4 import BeautifulSoup, Comment

from .config import settings
from .models import ScrapedPage

logger = logging.getLogger("research_agent.scraper")

# Tags that typically carry no useful content
_BOILERPLATE_TAGS = {"script", "style", "nav", "footer", "header", "aside", "form"}


def _clean_text(text: str) -> str:
    """Collapse whitespace and strip leading/trailing spaces."""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _extract_article(soup: BeautifulSoup) -> str:
    """Best-effort extraction of the main article body.

    Tries ``<article>`` first, then ``<main>``, then the largest ``<div>``
    by text length.
    """
    # Remove comments
    for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
        comment.extract()

    # Remove boilerplate elements
    for tag in soup.find_all(_BOILERPLATE_TAGS):
        tag.decompose()

    # Try semantic tags
    for selector in ("article", "main", '[role="main"]'):
        el = soup.select_one(selector)
        if el:
            return _clean_text(el.get_text(separator=" "))

    # Fallback: largest div by text length
    best_div = None
    best_len = 0
    for div in soup.find_all("div"):
        txt = div.get_text(separator=" ", strip=True)
        if len(txt) > best_len:
            best_len = len(txt)
            best_div = div
    if best_div:
        return _clean_text(best_div.get_text(separator=" "))

    return _clean_text(soup.get_text(separator=" "))


def _extract_meta(soup: BeautifulSoup) -> dict[str, str | None]:
    """Pull author and date from common meta tags."""
    author = None
    date = None

    meta_author = soup.find("meta", attrs={"name": "author"})
    if meta_author and meta_author.get("content"):
        author = meta_author["content"].strip()

    meta_date = soup.find("meta", attrs={"property": "article:published_time"})
    if meta_date and meta_date.get("content"):
        date = meta_date["content"].strip()
    else:
        time_tag = soup.find("time")
        if time_tag and time_tag.get("datetime"):
            date = time_tag["datetime"].strip()

    return {"author": author, "published_date": date}


def scrape_url(url: str) -> ScrapedPage:
    """Fetch *url* and return a ``ScrapedPage`` with extracted content.

    Parameters
    ----------
    url:
        The URL to scrape.

    Returns
    -------
    ScrapedPage
        Populated with title, text content, author, and date.  If any error
        occurs during fetching or parsing the ``success`` flag is set to
        ``False`` and ``error`` contains the message.
    """
    logger.info("Scraping URL: %s", url)
    headers = {"User-Agent": settings.USER_AGENT}

    try:
        resp = requests.get(
            url,
            headers=headers,
            timeout=settings.REQUEST_TIMEOUT,
            allow_redirects=True,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Failed to fetch %s: %s", url, exc)
        return ScrapedPage(url=url, success=False, error=str(exc))

    content_type = resp.headers.get("Content-Type", "")
    if "text/html" not in content_type:
        logger.warning("Non-HTML content type for %s: %s", url, content_type)
        return ScrapedPage(url=url, success=False, error=f"Non-HTML content: {content_type}")

    soup = BeautifulSoup(resp.text, "html.parser")

    title = ""
    if soup.title:
        title = soup.title.get_text(strip=True)

    meta = _extract_meta(soup)
    article_text = _extract_article(soup)

    page = ScrapedPage(
        url=url,
        title=title,
        content=article_text,
        author=meta.get("author"),
        published_date=meta.get("published_date"),
        success=True,
    )
    logger.info(
        "Scraped %s — %d chars of content",
        url,
        len(page.content),
    )
    return page


def scrape_all(urls: list[str]) -> list[ScrapedPage]:
    """Scrape every URL in *urls* sequentially.

    Sequential fetching avoids overwhelming target servers and respects the
    configured ``REQUEST_TIMEOUT``.
    """
    pages: list[ScrapedPage] = []
    for url in urls:
        page = scrape_url(url)
        pages.append(page)
    return pages
