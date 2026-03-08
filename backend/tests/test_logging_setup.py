"""Tests for structured logging JSON formatter contract."""

import json
import logging

from app.logging_setup import JsonLogFormatter


def test_json_log_formatter_includes_standard_fields_and_extra_context():
    """Formatter emits JSON payload with level/message and custom extras."""
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="test.logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=42,
        msg="hello %s",
        args=("world",),
        exc_info=None,
    )
    record.repo = "org/repo"
    record.path = "src/file.py"

    payload = json.loads(formatter.format(record))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "test.logger"
    assert payload["message"] == "hello world"
    assert payload["repo"] == "org/repo"
    assert payload["path"] == "src/file.py"
    assert "timestamp" in payload
