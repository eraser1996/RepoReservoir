"""Vector storage and similarity search for chunks (pgvector)."""

from store.db import get_connection

EMBEDDING_DIM = 1536


def _embedding_to_str(embedding: list[float]) -> str:
    """Serialize embedding list for pgvector (e.g. '[0.1,0.2,...]')."""
    return "[" + ",".join(str(x) for x in embedding) + "]"


def update_chunk_embedding(chunk_id: str, embedding: list[float]) -> bool:
    """
    Store embedding for a chunk. Validates dimension and updates the row.
    Returns True if one row was updated.
    """
    if len(embedding) != EMBEDDING_DIM:
        raise ValueError(
            f"Embedding must have dimension {EMBEDDING_DIM}, got {len(embedding)}"
        )

    emb_str = _embedding_to_str(embedding)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "update chunks set embedding = %s::vector where id = %s",
                (emb_str, chunk_id),
            )
            n = cur.rowcount
        conn.commit()
    return n == 1


def find_similar_chunks(
    embedding: list[float],
    top_k: int = 10,
    min_similarity: float | None = None,
    repo: str | None = None,
    path_prefix: str | None = None,
    exclude_chunk_id: str | None = None,
) -> list[dict]:
    """
    Return chunks most similar to the given embedding (cosine similarity).
    Only considers rows with non-null embedding. Excludes exact self-matches
    by chunk id when used from the API with a specific chunk's embedding.
    Returns list of dicts: id, repo, path, chunk_type, name, start_line, end_line, similarity.
    """
    if len(embedding) != EMBEDDING_DIM:
        raise ValueError(
            f"Embedding must have dimension {EMBEDDING_DIM}, got {len(embedding)}"
        )

    emb_str = _embedding_to_str(embedding)
    top_k = max(1, min(top_k, 50))
    query = """
        select id, repo, path, chunk_type, name, start_line, end_line,
               1 - (embedding <=> %s::vector) as similarity
        from chunks
        where embedding is not null
          and (%s is null or repo = %s)
          and (%s is null or path like (%s || '%%'))
          and (%s is null or id::text <> %s)
        order by embedding <=> %s::vector
        limit %s
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    emb_str,
                    repo,
                    repo,
                    path_prefix,
                    path_prefix,
                    exclude_chunk_id,
                    exclude_chunk_id,
                    emb_str,
                    top_k,
                ),
            )
            rows = cur.fetchall()
    out = []
    for r in rows:
        sim = float(r[7])
        if min_similarity is not None and sim < min_similarity:
            continue
        out.append(
            {
                "id": str(r[0]),
                "repo": r[1],
                "path": r[2],
                "chunk_type": r[3],
                "name": r[4],
                "start_line": r[5],
                "end_line": r[6],
                "similarity": round(sim, 6),
            }
        )
    return out


def get_chunk_embedding(chunk_id: str) -> list[float] | None:
    """Return the embedding for a chunk, or None if not set or chunk missing."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "select embedding::text from chunks where id = %s",
                (chunk_id,),
            )
            row = cur.fetchone()
    if not row or not row[0]:
        return None
    # pgvector returns vector as string like '[0.1,0.2,...]'
    s = row[0].strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    return [float(x.strip()) for x in s.split(",")]
