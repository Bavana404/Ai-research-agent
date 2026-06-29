"""Thin wrapper around the OpenAI Chat Completions API.

Keeps all LLM interaction in one place so the rest of the agent never imports
``openai`` directly.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from openai import OpenAI

from .config import settings

logger = logging.getLogger("research_agent.llm")

# ---------------------------------------------------------------------------
# Client singleton (created lazily)
# ---------------------------------------------------------------------------

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------


def chat(
    messages: list[dict[str, str]],
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
    model: str | None = None,
) -> str:
    """Send a chat completion request and return the assistant's reply text.

    Parameters
    ----------
    messages:
        OpenAI-style message list (role / content).
    temperature:
        Sampling temperature override.
    max_tokens:
        Maximum output tokens override.
    model:
        Model identifier override.

    Returns
    -------
    str
        The raw assistant message content.
    """
    client = _get_client()
    params: dict[str, Any] = {
        "model": model or settings.MODEL_NAME,
        "messages": messages,
        "temperature": (
            temperature if temperature is not None else settings.TEMPERATURE
        ),
    }
    if max_tokens is not None:
        params["max_tokens"] = max_tokens
    elif settings.MAX_TOKENS:
        params["max_tokens"] = settings.MAX_TOKENS

    logger.debug("LLM request: %s", json.dumps(params, default=str)[:500])

    response = client.chat.completions.create(**params)
    content = response.choices[0].message.content or ""
    logger.debug("LLM response (first 300 chars): %s", content[:300])
    return content.strip()


def chat_json(
    messages: list[dict[str, str]],
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> Any:
    """Call ``chat()`` and parse the response as JSON.

    Falls back to extracting a JSON object/array from the text if the raw
    response is wrapped in markdown fences or other prose.
    """
    raw = chat(messages, temperature=temperature, max_tokens=max_tokens)
    return _extract_json(raw)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _extract_json(text: str) -> Any:
    """Best-effort extraction of a JSON value from *text*."""
    stripped = text.strip()

    # Try direct parse first
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass

    # Strip markdown code fences
    for fence in ("```json", "```"):
        if fence in stripped:
            start = stripped.index(fence) + len(fence)
            end = stripped.rfind("```")
            if end > start:
                candidate = stripped[start:end].strip()
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    continue

    # Look for first { or [
    for open_char, close_char in (("{", "}"), ("[", "]")):
        first = stripped.find(open_char)
        last = stripped.rfind(close_char)
        if first != -1 and last > first:
            try:
                return json.loads(stripped[first : last + 1])
            except json.JSONDecodeError:
                continue

    logger.warning("Failed to parse JSON from LLM response; returning raw text")
    return stripped
