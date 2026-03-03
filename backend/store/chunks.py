"""Store chunks (one per file for Week 1; real chunking in Week 2)."""
import hashlib
from typing import Any

from app.config import SUPABASE_URL, SUPABASE_KEY
from chunking.parser import parse_file_to_chunks

_client: Any = None


def _get_client():
    global _client
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")
        from supabase import create_client
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _client


def _content_hash(content: str) -> str:
    """SHA-256 hex digest of chunk content (same string we store)."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def save_chunks_for_file(
    raw_file_id: str,
    repo: str,
    path: str,
    content: str,
) -> list[str]:
    """
    Parse file into function/class chunks (or one file chunk), compute SHA per chunk,
    and batch insert. Returns list of inserted chunk ids.
    """
    descriptors = parse_file_to_chunks(path, content)
    rows = []
    for d in descriptors:
        rows.append({
            "raw_file_id": raw_file_id,
            "repo": repo,
            "path": path,
            "chunk_type": d.chunk_type,
            "name": d.name,
            "start_line": d.start_line,
            "end_line": d.end_line,
            "content": d.content,
            "content_hash": _content_hash(d.content),
        })
    if not rows:
        return []
    client = _get_client()
    result = client.table("chunks").insert(rows).execute()
    if result.data:
        return [r["id"] for r in result.data]
    return []


def save_chunk_for_file(
    raw_file_id: str,
    repo: str,
    path: str,
    content: str,
) -> str | None:
    """Insert one chunk per file (chunk_type='file', content_hash=null). Returns chunk id. Legacy."""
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
