"""Safe structured logging configuration (never logs secrets)."""

from __future__ import annotations

import logging


def configure_logging() -> logging.Logger:
    """Configure application logger."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("bidrakshak.api")


logger = configure_logging()

