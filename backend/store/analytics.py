"""Read-only analytics queries for the frontend dashboard."""

from typing import Any

from store.db import get_connection


def get_org_overview_metrics() -> dict[str, float | int]:
    """Return top-level organization metrics derived from stored data."""
    query = """
        select
            (select count(distinct repo) from raw_files) as repos_indexed,
            (select count(*) from chunks) as chunks_analyzed,
            (select count(distinct content_hash)
             from chunks
             where content_hash is not null) as unique_hashes,
            (select count(*)
             from chunks
             where content_hash is not null) as hashed_chunks,
            (select count(*) from raw_files) as files_analyzed,
            (select count(*) from chunks where chunk_type = 'function') as functions_detected
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            row = cursor.fetchone()

    repos_indexed = int(row[0] or 0)
    chunks_analyzed = int(row[1] or 0)
    unique_hashes = int(row[2] or 0)
    hashed_chunks = int(row[3] or 0)
    files_analyzed = int(row[4] or 0)
    functions_detected = int(row[5] or 0)

    duplication_percent = 0.0
    if hashed_chunks > 0:
        duplicated_chunks = max(hashed_chunks - unique_hashes, 0)
        duplication_percent = (duplicated_chunks / hashed_chunks) * 100.0

    return {
        "repos_indexed": repos_indexed,
        "chunks_analyzed": chunks_analyzed,
        "duplication_percent": round(duplication_percent, 2),
        "files_analyzed": files_analyzed,
        "functions_detected": functions_detected,
    }


def get_duplicate_clusters(limit: int = 100) -> list[dict[str, Any]]:
    """Return duplicate chunk clusters grouped by content hash."""
    query = """
        with duplicate_hashes as (
            select
                content_hash,
                count(*) as occurrences,
                count(distinct repo) as repo_count,
                min(length(coalesce(content, ''))) as min_content_length,
                max(length(coalesce(content, ''))) as max_content_length
            from chunks
            where content_hash is not null
            group by content_hash
            having count(*) > 1
            order by count(*) desc, count(distinct repo) desc
            limit %s
        )
        select
            d.content_hash,
            d.occurrences,
            d.repo_count,
            d.min_content_length,
            d.max_content_length,
            c.repo,
            c.path,
            c.chunk_type,
            c.name,
            c.start_line,
            c.end_line
        from duplicate_hashes d
        join chunks c
          on c.content_hash = d.content_hash
        order by d.occurrences desc, d.content_hash, c.repo, c.path, c.start_line
    """

    grouped: dict[str, dict[str, Any]] = {}
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (limit,))
            rows = cursor.fetchall()

    for row in rows:
        content_hash = str(row[0])
        if content_hash not in grouped:
            grouped[content_hash] = {
                "content_hash": content_hash,
                "occurrences": int(row[1] or 0),
                "repo_count": int(row[2] or 0),
                "min_content_length": int(row[3] or 0),
                "max_content_length": int(row[4] or 0),
                "locations": [],
            }

        grouped[content_hash]["locations"].append(
            {
                "repo": row[5],
                "path": row[6],
                "chunk_type": row[7],
                "name": row[8],
                "start_line": row[9],
                "end_line": row[10],
            }
        )

    return list(grouped.values())


def get_capability_summary(limit: int = 200) -> list[dict[str, Any]]:
    """Return a capability-oriented view grouped by chunk name across repos."""
    query = """
        with capability_rows as (
            select
                coalesce(nullif(trim(name), ''), path) as capability,
                chunk_type,
                count(*) as usage_count,
                count(distinct repo) as repo_count,
                array_agg(distinct repo order by repo) as repos
            from chunks
            group by coalesce(nullif(trim(name), ''), path), chunk_type
        )
        select
            capability,
            chunk_type,
            usage_count,
            repo_count,
            repos
        from capability_rows
        order by usage_count desc, repo_count desc, capability
        limit %s
    """

    capabilities: list[dict[str, Any]] = []
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, (limit,))
            rows = cursor.fetchall()

    for row in rows:
        capabilities.append(
            {
                "capability": row[0],
                "chunk_type": row[1],
                "usage_count": int(row[2] or 0),
                "repo_count": int(row[3] or 0),
                "repos": list(row[4] or []),
            }
        )

    return capabilities