"""Tests for merged PR webhook orchestration failure and skip handling."""

import asyncio
from unittest.mock import patch

from github.client import PRFileFetchResult
from github.webhook import handle_pr_merged


def _merged_payload(repo: str = "pilot-org/repo-a") -> dict:
    """Create a minimal merged PR payload for handler tests."""
    return {
        "repository": {"full_name": repo},
        "pull_request": {
            "number": 42,
            "merge_commit_sha": "abc123",
        },
    }


def test_handle_pr_merged_swallow_fetch_failures(monkeypatch):
    """GitHub file-list failures are logged and do not raise to caller."""
    monkeypatch.setattr("app.config.has_database_config", lambda: True)
    monkeypatch.setattr(
        "app.config.is_repo_in_pilot_scope",
        lambda _repo: (True, None),
    )

    async def fake_get_pr_files_and_content(*_args, **_kwargs):
        raise RuntimeError("github unavailable")

    monkeypatch.setattr(
        "github.client.get_pr_files_and_content",
        fake_get_pr_files_and_content,
    )

    with patch("github.webhook.logger.exception") as mock_exception:
        asyncio.run(handle_pr_merged(_merged_payload()))

    assert mock_exception.call_count == 1


def test_handle_pr_merged_tracks_skip_and_failure_reasons(monkeypatch):
    """Handler aggregates deterministic skip reasons and persistence failures."""
    monkeypatch.setattr("app.config.has_database_config", lambda: True)
    monkeypatch.setattr(
        "app.config.is_repo_in_pilot_scope",
        lambda _repo: (True, None),
    )
    monkeypatch.setattr(
        "app.config.is_path_excluded_by_pilot_scope",
        lambda path: path.startswith("docs/"),
    )

    async def fake_get_pr_files_and_content(*_args, **_kwargs):
        return [
            PRFileFetchResult("docs/readme.md", "text", None),
            PRFileFetchResult("src/ignored.txt", None, "unsupported_extension"),
            PRFileFetchResult("src/raw_insert.py", "print('a')", None),
            PRFileFetchResult("src/persist_fail.py", "print('b')", None),
        ]

    calls = {"count": 0}

    def fake_save_raw_file_with_chunks(**_kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            return None, []
        raise RuntimeError("db write failed")

    monkeypatch.setattr(
        "github.client.get_pr_files_and_content",
        fake_get_pr_files_and_content,
    )
    monkeypatch.setattr(
        "store.chunks.save_raw_file_with_chunks",
        fake_save_raw_file_with_chunks,
    )

    with patch("github.webhook.logger.info") as mock_info:
        with patch("github.webhook.logger.exception") as mock_exception:
            asyncio.run(handle_pr_merged(_merged_payload()))

    assert mock_exception.call_count == 1

    completion_call = next(
        call
        for call in mock_info.call_args_list
        if call.args and call.args[0] == "Merged PR ingestion completed"
    )
    summary = completion_call.kwargs["extra"]

    assert summary["saved_files"] == 0
    assert summary["skipped_files"] == 2
    assert summary["failed_files"] == 2
    assert summary["skip_reasons"]["scope_excluded_path"] == 1
    assert summary["skip_reasons"]["unsupported_extension"] == 1
    assert summary["skip_reasons"]["raw_file_insert_failed"] == 1
    assert summary["skip_reasons"]["persistence_error"] == 1


def test_handle_pr_merged_respects_repo_allowlist(monkeypatch):
    """Handler stops early when repository is outside pilot allowlist."""
    monkeypatch.setattr("app.config.has_database_config", lambda: True)
    monkeypatch.setattr(
        "app.config.is_repo_in_pilot_scope",
        lambda _repo: (False, "repo_not_allowlisted"),
    )

    with patch("github.webhook.logger.info") as mock_info:
        asyncio.run(handle_pr_merged(_merged_payload(repo="other-org/repo-z")))

    assert any(
        call.args and call.args[0] == "Skipping merged PR outside pilot scope"
        for call in mock_info.call_args_list
    )
