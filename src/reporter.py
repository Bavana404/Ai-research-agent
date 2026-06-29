"""Report generator — synthesises all gathered data into a structured report.

The generator receives the research question, source summaries, extracted
information, and citations, then asks the LLM to produce each section of the
report.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from .citations import CitationManager
from .config import settings
from .llm import chat
from .models import ExtractedInfo, ResearchReport, SourceSummary
from .utils import safe_filename

logger = logging.getLogger("research_agent.reporter")

_MAX_EXTRACTED_CHARS = 16000


def _build_context(
    question: str,
    plan_items: list[str],
    summaries: list[SourceSummary],
    extractions: list[ExtractedInfo],
    citation_mgr: CitationManager,
) -> str:
    """Assemble a text block that gives the LLM all the gathered evidence."""
    parts: list[str] = [
        f"RESEARCH QUESTION: {question}\n",
        "RESEARCH PLAN:",
    ]
    for item in plan_items:
        parts.append(f"- {item}")

    parts.append("\nSOURCE SUMMARIES:")
    for i, s in enumerate(summaries, start=1):
        citation_tag = citation_mgr.format_inline(s.url)
        parts.append(f"\n--- Source {i} {citation_tag} ---")
        parts.append(f"Title: {s.title}")
        parts.append(f"URL: {s.url}")
        parts.append(f"Summary: {s.summary}")

    parts.append("\nEXTRACTED INFORMATION:")
    for info in extractions:
        citation_tag = citation_mgr.format_inline(info.url)
        parts.append(f"\n--- {info.title} {citation_tag} ---")
        if info.main_ideas:
            parts.append("Main ideas: " + "; ".join(info.main_ideas))
        if info.key_facts:
            parts.append("Key facts: " + "; ".join(info.key_facts))
        if info.statistics:
            parts.append("Statistics: " + "; ".join(info.statistics))
        if info.organizations:
            parts.append("Organizations: " + ", ".join(info.organizations))
        if info.quotes:
            parts.append("Quotes: " + " | ".join(info.quotes))

    context = "\n".join(parts)
    # Truncate if excessively long
    if len(context) > _MAX_EXTRACTED_CHARS:
        context = context[:_MAX_EXTRACTED_CHARS] + "\n[Context truncated...]"
    return context


def _generate_section(
    context: str,
    section_name: str,
    instructions: str,
) -> str:
    """Ask the LLM to write one section of the report."""
    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": (
                "You are an expert research report writer. Using ONLY the "
                "provided context, write the '{section}' section of a "
                "research report.\n\n"
                "Rules:\n"
                "- Cite sources inline using [N] notation where N is the "
                "source number.\n"
                "- Be factual and precise.\n"
                "- Write in clear, formal English.\n"
                "- Do not fabricate information.\n\n"
                "{instructions}"
            ).format(section=section_name, instructions=instructions),
        },
        {"role": "user", "content": context},
    ]
    return chat(messages)


def generate_report(
    question: str,
    plan_items: list[str],
    summaries: list[SourceSummary],
    extractions: list[ExtractedInfo],
    citation_mgr: CitationManager,
) -> ResearchReport:
    """Generate the full research report.

    Parameters
    ----------
    question:
        The original user question.
    plan_items:
        Research plan sub-topics.
    summaries:
        Per-source summaries.
    extractions:
        Per-source extracted information.
    citation_mgr:
        The citation manager with numbered references.

    Returns
    -------
    ResearchReport
    """
    logger.info("Generating research report for: %s", question)
    context = _build_context(
        question, plan_items, summaries, extractions, citation_mgr
    )

    sections = {
        "executive_summary": (
            "Write a 100-200 word executive summary of the research findings.",
        ),
        "introduction": (
            "Write a brief introduction providing context for the research "
            "question and why it matters.",
        ),
        "key_findings": (
            "List and explain the 4-7 most important findings. Use bullet "
            "points and cite sources.",
        ),
        "detailed_analysis": (
            "Write a detailed 300-500 word analysis covering the main "
            "themes, technical details, and evidence.",
        ),
        "current_trends": (
            "Describe current trends and recent developments in this area.",
        ),
        "challenges": (
            "Discuss the key challenges, limitations, or criticisms mentioned "
            "in the sources.",
        ),
        "future_outlook": (
            "Describe the future outlook, predictions, or emerging directions.",
        ),
        "conclusion": (
            "Write a concise conclusion summarising the overall findings.",
        ),
    }

    report = ResearchReport(question=question)

    for attr, instructions in sections.items():
        logger.info("Generating section: %s", attr)
        value = _generate_section(context, attr.replace("_", " "), instructions)
        setattr(report, attr, value)

    report.citations = citation_mgr.citations
    report.references = citation_mgr.build_references()
    report.sources_used = len(summaries)

    logger.info("Report generated with %d sections", len(sections))
    return report


def save_report(report: ResearchReport) -> Path:
    """Persist the report as Markdown in the reports directory.

    Returns the file path of the saved report.
    """
    settings.ensure_directories()
    filename = safe_filename(report.question) + ".md"
    filepath = settings.REPORTS_DIR / filename

    filepath.write_text(report.to_markdown(), encoding="utf-8")
    logger.info("Report saved to %s", filepath)
    return filepath
