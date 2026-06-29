"""Centralized configuration for the AI Research Agent.

Loads environment variables and provides typed defaults for every setting
used across the agent pipeline.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Environment setup
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


def _env(key: str, default: str = "") -> str:
    """Read an environment variable with an optional default."""
    return os.getenv(key, default)


# ---------------------------------------------------------------------------
# Typed configuration dataclass
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Settings:
    """Immutable application settings populated from the environment."""

    # --- LLM settings ------------------------------------------------------
    OPENAI_API_KEY: str = field(default_factory=lambda: _env("OPENAI_API_KEY"))
    MODEL_NAME: str = field(default_factory=lambda: _env("MODEL_NAME", "gpt-4o-mini"))
    TEMPERATURE: float = field(
        default_factory=lambda: float(_env("TEMPERATURE", "0.3"))
    )
    MAX_TOKENS: int = field(default_factory=lambda: int(_env("MAX_TOKENS", "4096")))

    # --- Search settings ---------------------------------------------------
    TAVILY_API_KEY: str = field(default_factory=lambda: _env("TAVILY_API_KEY"))
    TOP_RESULTS: int = field(default_factory=lambda: int(_env("TOP_RESULTS", "5")))
    MAX_ARTICLES: int = field(default_factory=lambda: int(_env("MAX_ARTICLES", "10")))

    # --- Summarizer settings -----------------------------------------------
    MAX_SUMMARY_LENGTH: int = field(
        default_factory=lambda: int(_env("MAX_SUMMARY_LENGTH", "200"))
    )

    # --- HTTP settings -----------------------------------------------------
    REQUEST_TIMEOUT: int = field(
        default_factory=lambda: int(_env("REQUEST_TIMEOUT", "15"))
    )
    USER_AGENT: str = field(
        default_factory=lambda: _env(
            "USER_AGENT",
            "AIResearchAgent/1.0 (Research Bot)",
        )
    )

    # --- Paths -------------------------------------------------------------
    PROJECT_ROOT: Path = field(default_factory=lambda: _PROJECT_ROOT)
    REPORTS_DIR: Path = field(
        default_factory=lambda: _PROJECT_ROOT / "reports"
    )
    LOGS_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "logs")
    DATA_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "data")

    def ensure_directories(self) -> None:
        """Create required directories if they do not exist."""
        self.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        self.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

settings = Settings()
