"""Pydantic models that define every data structure flowing through the agent.

Each pipeline stage has a clear input/output contract expressed via these
models, making the agent easy to reason about and extend.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Planning
# ---------------------------------------------------------------------------

class ResearchPlan(BaseModel):
    """A structured research plan created from the user's question."""

    question: str = Field(..., description="The original research question.")
    plan_items: list[str] = Field(
        default_factory=list,
        description="Ordered list of research sub-topics to investigate.",
    )
    search_queries: list[str] = Field(
        default_factory=list,
        description="Search engine queries derived from the plan.",
    )


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

class SearchResult(BaseModel):
    """A single search result returned by the search engine."""

    url: str
    title: str
    snippet: str = ""


# ---------------------------------------------------------------------------
# Scraping / extraction
# ---------------------------------------------------------------------------

class ScrapedPage(BaseModel):
    """Raw scraped content from a web page."""

    url: str
    title: str = ""
    content: str = ""
    author: str | None = None
    published_date: str | None = None
    success: bool = True
    error: str | None = None


class ExtractedInfo(BaseModel):
    """Structured information extracted from a single article."""

    url: str
    title: str
    main_ideas: list[str] = Field(default_factory=list)
    statistics: list[str] = Field(default_factory=list)
    dates: list[str] = Field(default_factory=list)
    organizations: list[str] = Field(default_factory=list)
    key_facts: list[str] = Field(default_factory=list)
    quotes: list[str] = Field(default_factory=list)
    important_numbers: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Summarization
# ---------------------------------------------------------------------------

class SourceSummary(BaseModel):
    """Concise summary of a single source with citation metadata."""

    url: str
    title: str
    summary: str
    word_count: int = 0


# ---------------------------------------------------------------------------
# Citations
# ---------------------------------------------------------------------------

class Citation(BaseModel):
    """A numbered citation referencing a source."""

    index: int
    url: str
    title: str


# ---------------------------------------------------------------------------
# Final report
# ---------------------------------------------------------------------------

class ResearchReport(BaseModel):
    """The complete output of a research run."""

    question: str
    executive_summary: str = ""
    introduction: str = ""
    key_findings: str = ""
    detailed_analysis: str = ""
    current_trends: str = ""
    challenges: str = ""
    future_outlook: str = ""
    conclusion: str = ""
    citations: list[Citation] = Field(default_factory=list)
    references: str = ""
    sources_used: int = 0
    generated_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )

    # ------------------------------------------------------------------
    # Serialisation helpers
    # ------------------------------------------------------------------

    def to_markdown(self) -> str:
        """Render the report as a Markdown string."""
        sections = [
            (f"# {self.question}", ""),
            ("## Executive Summary", self.executive_summary),
            ("## Introduction", self.introduction),
            ("## Key Findings", self.key_findings),
            ("## Detailed Analysis", self.detailed_analysis),
            ("## Current Trends", self.current_trends),
            ("## Challenges", self.challenges),
            ("## Future Outlook", self.future_outlook),
            ("## Conclusion", self.conclusion),
            ("## References", self.references),
        ]
        parts: list[str] = []
        for heading, body in sections:
            parts.append(heading)
            if body:
                parts.append(body)
            parts.append("")
        return "\n".join(parts).strip() + "\n"

    def to_plain_text(self) -> str:
        """Render the report without Markdown formatting."""
        md = self.to_markdown()
        # Strip leading heading markers
        lines = []
        for line in md.splitlines():
            if line.startswith("#"):
                lines.append(line.lstrip("# ").strip())
            else:
                lines.append(line)
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        """Convert to a plain dictionary for serialisation."""
        return self.model_dump()
