"""Tests for deterministic GitHub client skip-rule decisions."""

import asyncio
import base64
from typing import Any

from github.client import _fetch_file_content, _skip_reason_for_path


class _FakeResponse:
    """Lightweight response object used for async client stubs."""

    def __init__(self, status_code: int, payload: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = "error"

    def json(self) -> dict:
        """Return JSON payload stub."""
        return self._payload


class _FakeAsyncClient:
    """Minimal async client with deterministic GET response."""

    def __init__(self, response: _FakeResponse):
        self._response = response

    async def get(self, *_args, **_kwargs) -> _FakeResponse:
        """Return preconfigured response for file fetch test."""
        return self._response


def test_skip_reason_for_excluded_path_is_deterministic():
    """Excluded docs path is always skipped as excluded_path."""
    assert _skip_reason_for_path("docs/guide.md") == "excluded_path"


def test_skip_reason_for_unsupported_extension_is_deterministic():
    """Unknown extension is skipped with unsupported_extension reason."""
    assert _skip_reason_for_path("src/file.unknown") == "unsupported_extension"


def test_fetch_file_content_returns_fetch_failed_reason_on_http_error():
    """Fetch status failures are mapped to fetch_failed_<status> reason."""
    client: Any = _FakeAsyncClient(_FakeResponse(status_code=404))

    content, skip_reason = asyncio.run(
        _fetch_file_content(
            client=client,
            owner="org",
            repo="repo",
            path="src/a.py",
            ref="abc",
            headers={},
        )
    )

    assert content is None
    assert skip_reason == "fetch_failed_404"


def test_fetch_file_content_detects_binary_payloads():
    """Base64 content containing null bytes is classified as binary_content."""
    payload = {
        "encoding": "base64",
        "content": base64.b64encode(b"\x00binary").decode("utf-8"),
    }
    client: Any = _FakeAsyncClient(
        _FakeResponse(status_code=200, payload=payload)
    )

    content, skip_reason = asyncio.run(
        _fetch_file_content(
            client=client,
            owner="org",
            repo="repo",
            path="src/image.py",
            ref="abc",
            headers={},
        )
    )

    assert content is None
    assert skip_reason == "binary_content"
