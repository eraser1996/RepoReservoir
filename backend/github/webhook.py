"""Webhook verification and PR merged event handling."""

import hashlib
import hmac
import logging
from collections import Counter
from typing import Any

logger = logging.getLogger(__name__)


def verify_signature(secret: str, body: bytes, signature_header: str) -> bool:
    """Verify GitHub webhook signature (X-Hub-Signature-256)."""
    if not secret or not signature_header or not body:
        return False
    if not signature_header.startswith("sha256="):
        return False

    computed = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={computed}", signature_header)


def is_pr_merged_event(payload: dict[str, Any]) -> bool:
    """Return True when payload is pull_request closed and merged."""
    return (
        payload.get("action") == "closed"
        and payload.get("pull_request", {}).get("merged") is True
    )


async def handle_pr_merged(payload: dict[str, Any]) -> None:
    """Process a merged PR with resilient file-level failure handling."""
    repo_full_name = payload.get("repository", {}).get("full_name")
    pr = payload.get("pull_request", {})
    pr_number = pr.get("number")
    merge_sha = pr.get("merge_commit_sha")

    if not repo_full_name or not pr_number or not merge_sha:
        logger.warning(
            "Missing merged PR metadata in payload",
            extra={
                "repo": repo_full_name,
                "pr_number": pr_number,
                "merge_sha": merge_sha,
            },
        )
        return

    from app.config import (
        has_database_config,
        is_path_excluded_by_pilot_scope,
        is_repo_in_pilot_scope,
    )

    in_scope, scope_reason = is_repo_in_pilot_scope(repo_full_name)
    if not in_scope:
        logger.info(
            "Skipping merged PR outside pilot scope",
            extra={
                "repo": repo_full_name,
                "pr_number": pr_number,
                "reason": scope_reason,
            },
        )
        return

    if not has_database_config():
        logger.warning("PostgreSQL not configured; skipping merged PR ingestion")
        return

    from github.client import get_pr_files_and_content
    from store.chunks import save_raw_file_with_chunks

    try:
        file_results = await get_pr_files_and_content(
            repo_full_name,
            pr_number,
            merge_sha,
        )
    except Exception as error:
        logger.exception("Failed to fetch merged PR files: %s", error)
        return

    counters = Counter(
        {
            "saved": 0,
            "skipped": 0,
            "failed": 0,
        }
    )
    skip_reasons: Counter[str] = Counter()

    for file_result in file_results:
        if is_path_excluded_by_pilot_scope(file_result.path):
            counters["skipped"] += 1
            skip_reasons["scope_excluded_path"] += 1
            continue

        if file_result.content is None:
            counters["skipped"] += 1
            skip_reasons[file_result.skip_reason or "unknown"] += 1
            continue

        try:
            raw_file_id, chunk_ids = save_raw_file_with_chunks(
                repo=repo_full_name,
                path=file_result.path,
                commit_sha=merge_sha,
                pr_number=pr_number,
                content=file_result.content,
            )
            if raw_file_id is None:
                counters["failed"] += 1
                skip_reasons["raw_file_insert_failed"] += 1
                continue

            counters["saved"] += 1
            logger.info(
                "Ingested merged PR file",
                extra={
                    "repo": repo_full_name,
                    "pr_number": pr_number,
                    "path": file_result.path,
                    "raw_file_id": raw_file_id,
                    "chunk_count": len(chunk_ids),
                },
            )
        except Exception as error:
            counters["failed"] += 1
            skip_reasons["persistence_error"] += 1
            logger.exception(
                "Failed to persist merged PR file %s: %s",
                file_result.path,
                error,
            )

    logger.info(
        "Merged PR ingestion completed",
        extra={
            "repo": repo_full_name,
            "pr_number": pr_number,
            "merge_sha": merge_sha,
            "saved_files": counters["saved"],
            "skipped_files": counters["skipped"],
            "failed_files": counters["failed"],
            "skip_reasons": dict(skip_reasons),
        },
    )
