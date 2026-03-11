"""GitHub API client for App authentication and file fetching."""

import logging
import time
from dataclasses import dataclass

import httpx
import jwt

from app.config import GITHUB_APP_ID, GITHUB_APP_PRIVATE_KEY

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"

SUPPORTED_CODE_EXTENSIONS = {
    "py",
    "js",
    "mjs",
    "cjs",
    "ts",
    "mts",
    "cts",
    "go",
    "java",
    "cs",
    "rs",
    "rb",
    "php",
}

EXCLUDED_PATH_PREFIXES = (
    "vendor/",
    "node_modules/",
    "docs/",
)

BINARY_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "gif",
    "bmp",
    "ico",
    "svg",
    "pdf",
    "zip",
    "gz",
    "tar",
    "7z",
    "mp3",
    "mp4",
    "mov",
    "woff",
    "woff2",
    "ttf",
    "otf",
    "exe",
    "dll",
    "so",
}


@dataclass
class PRFileFetchResult:
    """Fetch result for one changed file in a merged PR."""

    path: str
    content: str | None
    skip_reason: str | None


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
    token = jwt.encode(payload, GITHUB_APP_PRIVATE_KEY, algorithm="RS256")
    return token if isinstance(token, str) else token.decode("utf-8")


def _installation_token(owner: str, repo: str) -> str:
    """Get installation access token for the repo (sync)."""
    with httpx.Client() as client:
        install_resp = client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/installation",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {_create_jwt()}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
    if install_resp.status_code != 200:
        raise RuntimeError(
            "Failed to get installation: "
            f"{install_resp.status_code} {install_resp.text}"
        )

    installation_id = install_resp.json()["id"]

    with httpx.Client() as client:
        token_resp = client.post(
            f"{GITHUB_API}/app/installations/{installation_id}/access_tokens",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {_create_jwt()}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
    if token_resp.status_code != 201:
        raise RuntimeError(
            "Failed to get installation token: "
            f"{token_resp.status_code} {token_resp.text}"
        )
    return token_resp.json()["token"]


async def _installation_token_async(owner: str, repo: str) -> str:
    """Get installation token asynchronously via executor wrapper."""
    import asyncio

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: _installation_token(owner, repo))


def _extension(path: str) -> str:
    """Return lower-case extension for path without dot."""
    if "." not in path:
        return ""
    return path.rsplit(".", 1)[-1].lower()


def _skip_reason_for_path(path: str) -> str | None:
    """Return deterministic skip reason for unsupported scope, else None."""
    lowered = path.lower()

    for prefix in EXCLUDED_PATH_PREFIXES:
        if lowered.startswith(prefix):
            return "excluded_path"

    extension = _extension(lowered)
    if extension in BINARY_EXTENSIONS:
        return "binary_extension"
    if extension not in SUPPORTED_CODE_EXTENSIONS:
        return "unsupported_extension"

    return None


async def _fetch_file_content(
    client: httpx.AsyncClient,
    owner: str,
    repo: str,
    path: str,
    ref: str,
    headers: dict[str, str],
) -> tuple[str | None, str | None]:
    """Fetch UTF-8 file content and return content/skip reason tuple."""
    response = await client.get(
        f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}",
        headers=headers,
        params={"ref": ref},
    )
    if response.status_code != 200:
        logger.info(
            "Skipping file due to fetch failure",
            extra={
                "path": path,
                "status_code": response.status_code,
            },
        )
        return None, f"fetch_failed_{response.status_code}"

    payload = response.json()
    if isinstance(payload, dict) and payload.get("encoding") == "base64":
        import base64

        try:
            decoded = base64.b64decode(payload["content"])
            if b"\x00" in decoded:
                return None, "binary_content"
            return decoded.decode("utf-8", errors="strict"), None
        except Exception:
            return None, "non_utf8_content"

    return None, "unsupported_content_encoding"


async def get_pr_files_and_content(
    repo_full_name: str,
    pr_number: int,
    merge_sha: str,
) -> list[PRFileFetchResult]:
    """Fetch merged PR files and deterministic skip reasons for unsupported files."""
    owner, repo = repo_full_name.split("/", 1)
    token = await _installation_token_async(owner, repo)

    async with httpx.AsyncClient() as client:
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}/files",
            headers=headers,
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Failed to list PR files: {response.status_code} {response.text}"
            )

        results: list[PRFileFetchResult] = []
        for file_info in response.json():
            path = file_info.get("filename", "")
            if not path:
                results.append(PRFileFetchResult("", None, "missing_path"))
                continue

            if file_info.get("status") == "removed":
                results.append(PRFileFetchResult(path, None, "removed"))
                continue

            skip_reason = _skip_reason_for_path(path)
            if skip_reason is not None:
                results.append(PRFileFetchResult(path, None, skip_reason))
                continue

            content, fetch_skip_reason = await _fetch_file_content(
                client=client,
                owner=owner,
                repo=repo,
                path=path,
                ref=merge_sha,
                headers=headers,
            )
            results.append(PRFileFetchResult(path, content, fetch_skip_reason))

    return results
