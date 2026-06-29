"""Research agent orchestrator — the central loop that wires every stage together.

Workflow
--------
1. Receive user question
2. Create a research plan (planner)
3. Generate search queries (planner)
4. Search the web (search)
5. Scrape source pages (scraper)
6. Extract information (extractor)
7. Summarise each source (summarizer)
8. Build citations (citations)
9. Generate the final report (reporter)
10. Return the report
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .citations import CitationManager
from .config import settings
from .extractor import extract_info
from .models import (
    ExtractedInfo,
    ResearchPlan,
    ResearchReport,
    ScrapedPage,
    SourceSummary,
)
from .planner import create_research_plan
from .reporter import generate_report, save_report
from .scraper import scrape_all
from .search import search_all_queries
from .summarizer import summarize_all

logger = logging.getLogger("research_agent.agent")


# ---------------------------------------------------------------------------
# Progress callback type
# ---------------------------------------------------------------------------

ProgressCallback = Callable[[str, int, int], None]
"""Signature: callback(step_name, current_step, total_steps)"""


def _noop_progress(step: str, current: int, total: int) -> None:
    """Default no-op progress callback."""
    pass


# ---------------------------------------------------------------------------
# Research result container
# ---------------------------------------------------------------------------

@dataclass
class ResearchResult:
    """The full output of an agent run, including intermediate artefacts."""

    question: str
    plan: ResearchPlan | None = None
    search_results_count: int = 0
    pages_scraped: int = 0
    successful_scrapes: int = 0
    summaries: list[SourceSummary] = field(default_factory=list)
    extractions: list[ExtractedInfo] = field(default_factory=list)
    report: ResearchReport | None = None
    report_path: Path | None = None
    elapsed_seconds: float = 0.0


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def run_research(
    question: str,
    *,
    on_progress: ProgressCallback = _noop_progress,
    max_articles: int | None = None,
    auto_save: bool = True,
) -> ResearchResult:
    """Execute the full research pipeline for *question*.

    Parameters
    ----------
    question:
        The user's research question.
    on_progress:
        Optional callback invoked at each pipeline stage.
    max_articles:
        Override for the maximum number of articles to process.
    auto_save:
        When ``True`` the report is written to ``reports/`` automatically.

    Returns
    -------
    ResearchResult
    """
    total_steps = 7
    start = time.monotonic()
    result = ResearchResult(question=question)

    def progress(step: str, n: int) -> None:
        logger.info("STEP %d/%d — %s", n, total_steps, step)
        on_progress(step, n, total_steps)

    # ---- 1. Plan ---------------------------------------------------------
    progress("Creating research plan", 1)
    plan = create_research_plan(question)
    result.plan = plan

    # ---- 2. Search -------------------------------------------------------
    progress("Searching the web", 2)
    articles_limit = max_articles or settings.MAX_ARTICLES
    all_results = search_all_queries(plan.search_queries)
    # Trim to configured maximum
    all_results = all_results[:articles_limit]
    result.search_results_count = len(all_results)

    # ---- 3. Scrape -------------------------------------------------------
    progress("Scraping source pages", 3)
    urls = [r.url for r in all_results]
    pages = scrape_all(urls)
    result.pages_scraped = len(pages)
    result.successful_scrapes = sum(1 for p in pages if p.success)
    # Keep only successfully scraped pages for downstream processing
    valid_pages: list[ScrapedPage] = [p for p in pages if p.success]

    if not valid_pages:
        logger.warning("No pages were successfully scraped — report will be limited")
        # Create at least a minimal result so the pipeline can finish
        valid_pages = []

    # ---- 4. Extract ------------------------------------------------------
    progress("Extracting information", 4)
    extractions = [extract_info(p) for p in valid_pages]
    result.extractions = extractions

    # ---- 5. Summarise ----------------------------------------------------
    progress("Summarising sources", 5)
    summaries = summarize_all(valid_pages)
    result.summaries = summaries

    # ---- 6. Citations + report generation --------------------------------
    progress("Generating research report", 6)
    citation_mgr = CitationManager(summaries)
    report = generate_report(
        question=question,
        plan_items=plan.plan_items,
        summaries=summaries,
        extractions=extractions,
        citation_mgr=citation_mgr,
    )
    result.report = report

    # ---- 7. Save ---------------------------------------------------------
    progress("Saving report", 7)
    if auto_save:
        result.report_path = save_report(report)

    result.elapsed_seconds = time.monotonic() - start
    logger.info(
        "Research complete — %d sources, %.1fs elapsed",
        result.search_results_count,
        result.elapsed_seconds,
    )
    return result
