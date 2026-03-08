"""Store chunks (one per file for Week 1; real chunking in Week 2)."""
import hashlib

from psycopg import Connection

from chunking.parser import parse_file_to_chunks
from store.db import get_connection


def _content_hash(content: str) -> str:
    """SHA-256 hex digest of chunk content (same string we store)."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def get_chunk(chunk_id: str) -> dict | None:
    """Return a chunk by id (id, content, repo, path, chunk_type, name, etc.) or None."""
    query = """
        select id, repo, path, chunk_type, name, start_line, end_line, content
        from chunks
        where id = %s
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (chunk_id,))
            row = cur.fetchone()
    if not row:
        return None
    return {
        "id": str(row[0]),
        "repo": row[1],
        "path": row[2],
        "chunk_type": row[3],
        "name": row[4],
        "start_line": row[5],
        "end_line": row[6],
        "content": row[7] or "",
    }


def save_chunks_for_file(
    raw_file_id: str,
    repo: str,
    path: str,
    content: str,
    conn: Connection | None = None,
) -> list[str]:
    """
    Parse file into function/class chunks (or one file chunk), compute SHA per chunk,
    and batch insert. Returns list of inserted chunk ids.
    """
    descriptors = parse_file_to_chunks(path, content)
    rows = []
    for d in descriptors:
        rows.append(
            {
                "raw_file_id": raw_file_id,
                "repo": repo,
                "path": path,
                "chunk_type": d.chunk_type,
                "name": d.name,
                "start_line": d.start_line,
                "end_line": d.end_line,
                "content": d.content,
                "content_hash": _content_hash(d.content),
            }
        )
    if not rows:
        return []
    query = """
        insert into chunks (
            raw_file_id,
            repo,
            path,
            chunk_type,
            name,
            start_line,
            end_line,
            content,
            content_hash
        )
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        returning id
    """
    inserted_ids: list[str] = []

    if conn is not None:
        with conn.cursor() as cursor:
            for row in rows:
                cursor.execute(
                    query,
                    (
                        row["raw_file_id"],
                        row["repo"],
                        row["path"],
                        row["chunk_type"],
                        row["name"],
                        row["start_line"],
                        row["end_line"],
                        row["content"],
                        row["content_hash"],
                    ),
                )
                inserted = cursor.fetchone()
                if inserted:
                    inserted_ids.append(str(inserted[0]))
        return inserted_ids

    with get_connection() as connection:
        with connection.cursor() as cursor:
            for row in rows:
                cursor.execute(
                    query,
                    (
                        row["raw_file_id"],
                        row["repo"],
                        row["path"],
                        row["chunk_type"],
                        row["name"],
                        row["start_line"],
                        row["end_line"],
                        row["content"],
                        row["content_hash"],
                    ),
                )
                inserted = cursor.fetchone()
                if inserted:
                    inserted_ids.append(str(inserted[0]))
        connection.commit()

    return inserted_ids


def save_raw_file_with_chunks(
    repo: str,
    path: str,
    commit_sha: str,
    pr_number: int,
    content: str,
) -> tuple[str | None, list[str]]:
    """Persist raw file and chunks atomically for a single ingestion unit."""
    from store.raw_files import save_raw_file

    with get_connection() as conn:
        try:
            raw_file_id = save_raw_file(
                repo=repo,
                path=path,
                commit_sha=commit_sha,
                pr_number=pr_number,
                content=content,
                conn=conn,
            )
            if not raw_file_id:
                conn.rollback()
                return None, []

            chunk_ids = save_chunks_for_file(
                raw_file_id=raw_file_id,
                repo=repo,
                path=path,
                content=content,
                conn=conn,
            )
            conn.commit()
            return raw_file_id, chunk_ids
        except Exception:
            conn.rollback()
            raise


def save_chunk_for_file(
    raw_file_id: str,
    repo: str,
    path: str,
    content: str,
) -> str | None:
    """Insert one chunk per file (chunk_type='file', content_hash=null). Returns chunk id. Legacy."""
    query = """
        insert into chunks (
            raw_file_id,
            repo,
            path,
            chunk_type,
            name,
            start_line,
            end_line,
            content,
            content_hash
        )
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        returning id
    """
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
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                query,
                (
                    row["raw_file_id"],
                    row["repo"],
                    row["path"],
                    row["chunk_type"],
                    row["name"],
                    row["start_line"],
                    row["end_line"],
                    row["content"],
                    row["content_hash"],
                ),
            )
            inserted = cursor.fetchone()
        conn.commit()
    if not inserted:
        return None
    return str(inserted[0])
