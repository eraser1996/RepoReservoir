"""Store raw file content in PostgreSQL."""

from store.db import get_connection


def save_raw_file(
    repo: str,
    path: str,
    commit_sha: str,
    pr_number: int,
    content: str,
) -> str | None:
    """Insert raw file row and return its UUID string when successful."""
    query = """
        insert into raw_files (repo, path, commit_sha, pr_number, content)
        values (%s, %s, %s, %s, %s)
        returning id
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                query,
                (repo, path, commit_sha, pr_number, content),
            )
            inserted = cursor.fetchone()
        conn.commit()
    if not inserted:
        return None
    return str(inserted[0])
