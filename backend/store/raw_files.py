"""Store raw file content in PostgreSQL."""

from psycopg import Connection

from store.db import get_connection


def save_raw_file(
    repo: str,
    path: str,
    commit_sha: str,
    pr_number: int,
    content: str,
    conn: Connection | None = None,
) -> str | None:
    """Insert raw file row and return its UUID string when successful."""
    query = """
        insert into raw_files (repo, path, commit_sha, pr_number, content)
        values (%s, %s, %s, %s, %s)
        returning id
    """
    if conn is not None:
        with conn.cursor() as cursor:
            cursor.execute(
                query,
                (repo, path, commit_sha, pr_number, content),
            )
            inserted = cursor.fetchone()
    else:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    query,
                    (repo, path, commit_sha, pr_number, content),
                )
                inserted = cursor.fetchone()
            connection.commit()

    if not inserted:
        return None
    return str(inserted[0])
