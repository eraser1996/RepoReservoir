"""GitHub API client for App authentication and file fetching."""
import logging
import time
from typing import Any

import httpx
import jwt

from app.config import GITHUB_APP_ID, GITHUB_APP_PRIVATE_KEY

logger = logging.getLogger(__name__)

# GitHub API base
GITHUB_API = "https://api.github.com"


def _create_jwt() -> str:
    """Create a JWT for GitHub App authentication."""
    if not GITHUB_APP_ID or not GITHUB_APP_PRIVATE_KEY:
        raise ValueError("GITHUB_APP_ID and GITHUB_APP_PRIVATE_KEY must be set")
    now = int(time.time())
    payload = {
        "iat": now,
        "exp": now + 600,
        "iss": int(GITHUB_APP_ID),
    }
    token = jwt.encode(
        payload,
        GITHUB_APP_PRIVATE_KEY,
        algorithm="RS256",
    )
    return token if isinstance(token, str) else token.decode("utf-8")


def _installation_token(owner: str, repo: str) -> str:
    """Get installation access token for the repo (sync)."""
    with httpx.Client() as client:
        resp = client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/installation",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {_create_jwt()}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Failed to get installation: {resp.status_code} {resp.text}")
    inst = resp.json()
    installation_id = inst["id"]

    with httpx.Client() as client:
        resp = client.post(
            f"{GITHUB_API}/app/installations/{installation_id}/access_tokens",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {_create_jwt()}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
    if resp.status_code != 201:
        raise RuntimeError(f"Failed to get installation token: {resp.status_code} {resp.text}")
    return resp.json()["token"]


async def get_pr_files_and_content(
    repo_full_name: str,
    pr_number: int,
    merge_sha: str,
) -> list[tuple[str, str | None]]:
    """
    List PR changed files and fetch raw content for each (skip binary/deleted).
    Returns list of (path, content) with content None for skipped files.
    """
    owner, repo = repo_full_name.split("/", 1)
    token = await _installation_token_async(owner, repo)

    async with httpx.AsyncClient() as client:
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        # List PR files
        resp = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}/files",
            headers=headers,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Failed to list PR files: {resp.status_code} {resp.text}")

        files = resp.json()
        result: list[tuple[str, str | None]] = []

        for f in files:
            path = f.get("filename", "")
            status = f.get("status")
            if status == "removed":
                result.append((path, None))
                continue
            # Skip binary by extension or patch
            patch = f.get("patch") or ""
            if not patch and path:
                # Could be binary; try to fetch and skip if not decodable
                pass
            content = await _fetch_file_content(client, owner, repo, path, merge_sha, headers)
            result.append((path, content))

    return result


async def _installation_token_async(owner: str, repo: str) -> str:
    """Get installation token (async wrapper, runs sync in executor)."""
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: _installation_token(owner, repo))


async def _fetch_file_content(
    client: httpx.AsyncClient,
    owner: str,
    repo: str,
    path: str,
    ref: str,
    headers: dict[str, str],
) -> str | None:
    """Fetch raw file content; return None if binary or error."""
    resp = await client.get(
        f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}",
        headers=headers,
        params={"ref": ref},
    )
    if resp.status_code != 200:
        logger.debug("Skip %s: %s %s", path, resp.status_code, resp.text[:200])
        return None
    data = resp.json()
    if isinstance(data, dict) and data.get("encoding") == "base64":
        import base64
        try:
            return base64.b64decode(data["content"]).decode("utf-8", errors="strict")
        except Exception:
            return None
    return None
