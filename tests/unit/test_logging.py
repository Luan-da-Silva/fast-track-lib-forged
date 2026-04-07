"""Unit tests for kunumi_agent_framework._logging."""

from __future__ import annotations

from kunumi_agent_framework._logging import logger, setup_logging


class TestLogging:
    """Tests for the logging module."""

    def test_logger_is_not_none(self) -> None:
        """Logger is available."""
        assert logger is not None

    def test_setup_logging_does_not_raise(self) -> None:
        """setup_logging with various args doesn't raise."""
        setup_logging(level="DEBUG")
        setup_logging(level="WARNING", serialize=True)
        setup_logging()  # restore default

    def test_logger_can_log(self) -> None:
        """Logger can produce messages without errors."""
        # This should not raise
        logger.debug("Test debug message")
        logger.info("Test info message")
        logger.warning("Test warning message")
