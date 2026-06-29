"""Research planner — breaks a question into actionable research steps.

The planner uses the LLM to decompose a user question into sub-topics and
then converts those sub-topics into targeted search engine queries.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from .llm import chat_json
from .models import ResearchPlan

logger = logging.getLogger("research_agent.planner")

_SYSTEM_PROMPT = """\
You are an expert research planner. Given a research question, produce a
JSON object with exactly two keys:

1. "plan_items": an ordered list of 5-8 specific sub-topics to investigate.
2. "search_queries": a list of 5-8 search engine queries that will find
   high-quality web sources for each sub-topic.

Return ONLY valid JSON, no extra text.
"""


def create_research_plan(question: str) -> ResearchPlan:
    """Decompose *question* into a structured research plan.

    Parameters
    ----------
    question:
        The user's original research question.

    Returns
    -------
    ResearchPlan
        Contains ``plan_items`` and ``search_queries``.
    """
    logger.info("Planning research for: %s", question)

    messages: list[dict[str, str]] = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": f"Research question: {question}"},
    ]

    raw: Any = chat_json(messages)
    if isinstance(raw, str):
        # The LLM returned plain text instead of JSON — best-effort parse
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            raw = {}

    plan_items = raw.get("plan_items", []) if isinstance(raw, dict) else []
    search_queries = raw.get("search_queries", []) if isinstance(raw, dict) else []

    plan = ResearchPlan(
        question=question,
        plan_items=plan_items,
        search_queries=search_queries,
    )

    logger.info(
        "Created plan with %d items and %d queries",
        len(plan.plan_items),
        len(plan.search_queries),
    )
    return plan
