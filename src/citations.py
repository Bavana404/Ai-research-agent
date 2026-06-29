"""Citation manager — assigns numbered citations and builds reference lists.

Citations are tied to source URLs so every factual statement in the final
report can be traced back to its origin.
"""

from __future__ import annotations

import logging

from .models import Citation, SourceSummary

logger = logging.getLogger("research_agent.citations")


class CitationManager:
    """Tracks numbered citations across a research run.

    Parameters
    ----------
    summaries:
        The list of source summaries produced by the summarizer.
    """

    def __init__(self, summaries: list[SourceSummary]) -> None:
        self._citations: list[Citation] = []
        self._url_to_index: dict[str, int] = {}

        for idx, s in enumerate(summaries, start=1):
            citation = Citation(index=idx, url=s.url, title=s.title)
            self._citations.append(citation)
            self._url_to_index[s.url] = idx

        logger.info("Created %d citations", len(self._citations))

    @property
    def citations(self) -> list[Citation]:
        return list(self._citations)

    def lookup(self, url: str) -> int | None:
        """Return the citation index for *url*, or ``None`` if unknown."""
        return self._url_to_index.get(url)

    def format_inline(self, url: str) -> str:
        """Return an inline citation string like ``[1]``."""
        idx = self.lookup(url)
        if idx is not None:
            return f"[{idx}]"
        return ""

    def build_references(self) -> str:
        """Build a Markdown-formatted numbered reference list."""
        lines: list[str] = []
        for c in self._citations:
            lines.append(f"[{c.index}] {c.title} — {c.url}")
        return "\n".join(lines)

    def inline_citations_text(self) -> str:
        """Return a newline-separated list of ``[N] URL`` pairs."""
        lines = [f"[{c.index}] {c.url}" for c in self._citations]
        return "\n".join(lines)
