"""Tests for webhook signature validation and merged-event gating."""

import hashlib
import hmac
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def _sign(secret: str, body: bytes) -> str:
    """Build GitHub sha256 signature header value for request body."""
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def test_webhook_invalid_signature_returns_401(monkeypatch):
    """Webhook endpoint rejects payloads with invalid signatures."""
    monkeypatch.setattr("app.main.WEBHOOK_SECRET", "test-secret")
    client = TestClient(app)

    payload = {"action": "closed", "pull_request": {"merged": True}}
    response = client.post(
        "/webhook",
        headers={
            "X-Hub-Signature-256": "sha256=bad",
            "X-GitHub-Event": "pull_request",
        },
        json=payload,
    )

    assert response.status_code == 401


@patch("app.main.asyncio.create_task")
def test_webhook_non_pull_request_event_is_ignored(mock_create_task, monkeypatch):
    """Webhook endpoint ignores non-pull_request event types."""
    monkeypatch.setattr("app.main.WEBHOOK_SECRET", "test-secret")
    client = TestClient(app)

    payload = b"{}"
    response = client.post(
        "/webhook",
        headers={
            "X-Hub-Signature-256": _sign("test-secret", payload),
            "X-GitHub-Event": "push",
        },
        content=payload,
    )

    assert response.status_code == 200
    mock_create_task.assert_not_called()


@patch("app.main.asyncio.create_task")
def test_webhook_unmerged_pr_event_is_ignored(mock_create_task, monkeypatch):
    """Webhook endpoint ignores pull_request events that are not merged."""
    monkeypatch.setattr("app.main.WEBHOOK_SECRET", "test-secret")
    client = TestClient(app)

    payload = b'{"action":"closed","pull_request":{"merged":false}}'
    response = client.post(
        "/webhook",
        headers={
            "X-Hub-Signature-256": _sign("test-secret", payload),
            "X-GitHub-Event": "pull_request",
            "Content-Type": "application/json",
        },
        content=payload,
    )

    assert response.status_code == 200
    mock_create_task.assert_not_called()


@patch("app.main.asyncio.create_task")
def test_webhook_merged_pr_event_schedules_background_task(
    mock_create_task,
    monkeypatch,
):
    """Webhook endpoint schedules merged PR handling asynchronously."""
    monkeypatch.setattr("app.main.WEBHOOK_SECRET", "test-secret")

    async def fake_handle(payload):
        return None

    monkeypatch.setattr("app.main.handle_pr_merged", fake_handle)
    mock_create_task.side_effect = lambda coro: coro.close()
    client = TestClient(app)

    payload = (
        b'{"action":"closed","pull_request":{"merged":true},'
        b'"repository":{"full_name":"org/repo"}}'
    )
    response = client.post(
        "/webhook",
        headers={
            "X-Hub-Signature-256": _sign("test-secret", payload),
            "X-GitHub-Event": "pull_request",
            "Content-Type": "application/json",
        },
        content=payload,
    )

    assert response.status_code == 200
    assert mock_create_task.call_count == 1
