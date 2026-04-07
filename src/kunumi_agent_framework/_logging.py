"""Internal loguru configuration for the Kunumi Agent Framework.

This module centralizes logging setup so every module in the package
uses the same ``loguru`` logger with consistent formatting.

.. note::
   This is a private module (prefixed with ``_``). External consumers
   should import ``loguru.logger`` directly or use the re-export from
   the package root.
"""

from __future__ import annotations

import sys
from typing import Any

from loguru import logger as _loguru_logger

__all__: list[str] = ["logger", "setup_logging"]

# Remove default handler so we can configure our own
_loguru_logger.remove()

# Default format includes agent context when available
_DEFAULT_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
    "<level>{message}</level>"
)


def setup_logging(
    *,
    level: str = "INFO",
    fmt: str | None = None,
    serialize: bool = False,
) -> None:
    """Configure the package-wide loguru logger.

    Parameters
    ----------
    level : str
        Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    fmt : str or None
        Custom loguru format string. Uses package default if ``None``.
    serialize : bool
        If ``True``, emit JSON-structured logs instead of plain text.
    """
    _loguru_logger.remove()
    _loguru_logger.add(
        sys.stderr,
        level=level,
        format=fmt or _DEFAULT_FORMAT,
        serialize=serialize,
        backtrace=True,
        diagnose=False,
    )


# Apply default configuration on import
setup_logging()

# Re-export for convenience
logger: Any = _loguru_logger
