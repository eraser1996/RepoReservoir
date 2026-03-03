"""Webhook verification and PR merged event handling."""
import hashlib
import hmac
import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


def verify_signature(secret: str, body: bytes, signature_header: str) -> bool:
    """Verify GitHub webhook signature (X-Hub-Signature-256)."""
    if not secret or not signature_header or not body:
        return False
    if not signature_header.startswith("sha256="):
        return False
    expected = signature_header[7:]
    computed = hmac.new(
        secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest("sha256=" + computed, signature_header)


def is_pr_merged_event(payload: dict[str, Any]) -> bool:
    """True if payload is pull_request closed and merged."""
    return (
        payload.get("action") == "closed"
        and payload.get("pull_request", {}).get("merged") is True
    )


async def handle_pr_merged(payload: dict[str, Any]) -> None:
    """Process a merged PR: fetch changed files and store them."""
    repo_full_name = payload.get("repository", {}).get("full_name")
    pr = payload.get("pull_request", {})
    pr_number = pr.get("number")
    merge_sha = pr.get("merge_commit_sha")

    if not repo_full_name or not pr_number or not merge_sha:
        logger.warning("Missing repo, pr_number, or merge_commit_sha in payload")
        return

    logger.info("PR merged: repo=%s pr=%s merge_sha=%s", repo_full_name, pr_number, merge_sha)

    from app.config import SUPABASE_URL, SUPABASE_KEY
    if not SUPABASE_URL or not SUPABASE_KEY:
        logger.warning("Supabase not configured; skipping file storage")
        return

    from github.client import get_pr_files_and_content
    from store.raw_files import save_raw_file
    from store.chunks import save_chunks_for_file

    try:
        files_with_content = await get_pr_files_and_content(repo_full_name, pr_number, merge_sha)
    except Exception as e:
        logger.exception("Failed to fetch PR files: %s", e)
        return

    for path, content in files_with_content:
        if content is None:
            continue
        try:
            raw_id = save_raw_file(repo_full_name, path, merge_sha, pr_number, content)
            if raw_id:
                save_chunks_for_file(raw_id, repo_full_name, path, content)
        except Exception as e:
            logger.exception("Failed to save file %s: %s", path, e)
