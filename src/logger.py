"""Logging configuration for the AI Research Agent.

Sets up both console and file logging with structured formatting.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from .config import settings


def get_logger(name: str = "research_agent") -> logging.Logger:
    """Return a pre-configured logger with console + file handlers.

    Parameters
    ----------
    name:
        Logger namespace.  The root agent uses ``"research_agent"`` while
        sub-modules use ``"research_agent.<module>"``.

    Returns
    -------
    logging.Logger
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # Ensure log directory exists
    settings.ensure_directories()
    log_file = settings.LOGS_DIR / "agent.log"

    # --- File handler (detailed) ----------------------------------------
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(fh)

    # --- Console handler (concise) --------------------------------------
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(levelname)-8s | %(message)s"))
    logger.addHandler(ch)

    return logger
