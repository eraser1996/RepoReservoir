"""Integration test for pgvector-backed embedding storage and similarity search."""

from uuid import uuid4

import pytest

from store.chunks import save_chunks_for_file
from store.db import ensure_vector_schema, get_connection
from store.raw_files import save_raw_file
from store.vectors import EMBEDDING_DIM, find_similar_chunks, update_chunk_embedding


def _embedding(index: int) -> list[float]:
    """Create a sparse, deterministic embedding vector for similarity tests."""
    values = [0.0] * EMBEDDING_DIM
    values[index] = 1.0
    return values


def _can_connect_db() -> bool:
    """Return True when PostgreSQL is reachable for integration testing."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("select 1")
                cur.fetchone()
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _can_connect_db(), reason="PostgreSQL not reachable")
def test_store_embeddings_and_query_similarity_with_pgvector():
    """Persist vectors and verify cosine similarity query returns expected chunks."""
    ensure_vector_schema()

    repo = f"integration-week3-{uuid4().hex[:8]}"
    raw_file_ids: list[str] = []
    chunk_ids: list[str] = []

    try:
        for file_name, content in [
            ("a.txt", "first chunk"),
            ("b.txt", "second chunk"),
            ("c.txt", "third chunk"),
        ]:
            raw_file_id = save_raw_file(
                repo=repo,
                path=file_name,
                commit_sha="integration",
                pr_number=0,
                content=content,
            )
            assert raw_file_id is not None
            raw_file_ids.append(raw_file_id)

            inserted_chunks = save_chunks_for_file(
                raw_file_id=raw_file_id,
                repo=repo,
                path=file_name,
                content=content,
            )
            assert len(inserted_chunks) == 1
            chunk_ids.append(inserted_chunks[0])

        first_chunk, second_chunk, third_chunk = chunk_ids
        assert update_chunk_embedding(first_chunk, _embedding(0)) is True
        assert update_chunk_embedding(second_chunk, _embedding(0)) is True
        assert update_chunk_embedding(third_chunk, _embedding(1)) is True

        similar = find_similar_chunks(
            _embedding(0),
            top_k=100,
            min_similarity=0.99,
        )
        similar_ids = {item["id"] for item in similar}

        assert first_chunk in similar_ids
        assert second_chunk in similar_ids
        assert third_chunk not in similar_ids
    finally:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("delete from chunks where repo = %s", (repo,))
                cur.execute("delete from raw_files where repo = %s", (repo,))
            conn.commit()
