"""Store chunks (one per file for Week 1; real chunking in Week 2)."""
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


def save_chunk_for_file(
    raw_file_id: str,
    repo: str,
    path: str,
    content: str,
) -> str | None:
    """Insert one chunk per file (chunk_type='file', content_hash=null). Returns chunk id."""
    client = _get_client()
    row = {
        "raw_file_id": raw_file_id,
        "repo": repo,
        "path": path,
        "chunk_type": "file",
        "name": path.split("/")[-1] if "/" in path else path,
        "start_line": 1,
        "end_line": content.count("\n") + 1 if content else 0,
        "content": content,
        "content_hash": None,
    }
    result = client.table("chunks").insert(row).execute()
    if result.data and len(result.data) == 1:
        return result.data[0]["id"]
    return None
