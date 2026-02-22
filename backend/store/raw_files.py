"""Store raw file content in Supabase."""
from typing import Any

from app.config import SUPABASE_URL, SUPABASE_KEY

_client: Any = None


def _get_client():
    global _client
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")
        from supabase import create_client
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _client


def save_raw_file(
    repo: str,
    path: str,
    commit_sha: str,
    pr_number: int,
    content: str,
) -> str | None:
    """Insert raw file row. Returns id if successful."""
    client = _get_client()
    row = {
        "repo": repo,
        "path": path,
        "commit_sha": commit_sha,
        "pr_number": pr_number,
        "content": content,
    }
    result = client.table("raw_files").insert(row).execute()
    if result.data and len(result.data) == 1:
        return result.data[0]["id"]
    return None
