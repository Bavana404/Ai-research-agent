"""Small utility functions shared across the agent pipeline."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path


def slugify(text: str, max_length: int = 80) -> str:
    """Convert *text* into a filesystem-safe slug.

    >>> slugify("What is RAG?")
    'what-is-rag'
    """
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text).strip("-")
    return text[:max_length]


def truncate(text: str, max_words: int) -> str:
    """Return *text* truncated to at most *max_words* words."""
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]) + "..."


def content_hash(text: str) -> str:
    """Return a short SHA-256 hex digest for deduplication."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def safe_filename(name: str) -> str:
    """Sanitise a string for use as a file name."""
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    return name.strip()[:120]


def ensure_dir(path: Path) -> Path:
    """Create the directory at *path* (and parents) if needed and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path
