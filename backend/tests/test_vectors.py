"""Tests for store.vectors (update_chunk_embedding, find_similar_chunks, get_chunk_embedding)."""
from unittest.mock import MagicMock, patch

import pytest

from store.vectors import (
    EMBEDDING_DIM,
    find_similar_chunks,
    get_chunk_embedding,
    update_chunk_embedding,
)


def _make_embedding(scale: float = 1.0) -> list[float]:
    return [scale * (i / EMBEDDING_DIM) for i in range(EMBEDDING_DIM)]


def test_update_chunk_embedding_wrong_dim_raises():
    """update_chunk_embedding raises ValueError if embedding length != EMBEDDING_DIM."""
    with pytest.raises(ValueError, match="Embedding must have dimension"):
        update_chunk_embedding("chunk-id", [0.1, 0.2])


@patch("store.vectors.get_connection")
def test_update_chunk_embedding_executes_update(mock_get_connection):
    """update_chunk_embedding runs UPDATE with vector cast and returns True when rowcount is 1."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.rowcount = 1

    embedding = _make_embedding()
    result = update_chunk_embedding("chunk-uuid", embedding)

    assert result is True
    mock_cursor.execute.assert_called_once()
    call_args = mock_cursor.execute.call_args[0]
    assert "update chunks set embedding" in call_args[0].lower()
    assert "::vector" in call_args[0]
    assert call_args[1][1] == "chunk-uuid"
    # First arg is embedding string like "[0.0,0.0001,...]"
    assert call_args[1][0].startswith("[")
    assert call_args[1][0].endswith("]")
    mock_connection.commit.assert_called_once()


@patch("store.vectors.get_connection")
def test_update_chunk_embedding_returns_false_when_no_row(mock_get_connection):
    """When no row is updated, returns False."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.rowcount = 0

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor

    result = update_chunk_embedding("missing-id", _make_embedding())
    assert result is False


def test_find_similar_chunks_wrong_dim_raises():
    """find_similar_chunks raises ValueError if embedding length != EMBEDDING_DIM."""
    with pytest.raises(ValueError, match="Embedding must have dimension"):
        find_similar_chunks([0.1, 0.2], top_k=5)


@patch("store.vectors.get_connection")
def test_find_similar_chunks_returns_ordered_results(mock_get_connection):
    """find_similar_chunks executes similarity query and returns list of dicts with similarity."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = [
        (
            "id-1",
            "org/repo1",
            "pkg/a.py",
            "function",
            "foo",
            1,
            10,
            0.95,
        ),
        (
            "id-2",
            "org/repo2",
            "lib/b.py",
            "class",
            "Bar",
            5,
            20,
            0.82,
        ),
    ]

    results = find_similar_chunks(_make_embedding(), top_k=10)

    assert len(results) == 2
    assert results[0]["id"] == "id-1"
    assert results[0]["repo"] == "org/repo1"
    assert results[0]["similarity"] == 0.95
    assert results[1]["id"] == "id-2"
    assert results[1]["similarity"] == 0.82
    call_args = mock_cursor.execute.call_args[0]
    assert "<=>" in call_args[0]
    assert "order by" in call_args[0].lower()
    assert call_args[1][-1] == 10


@patch("store.vectors.get_connection")
def test_find_similar_chunks_filters_by_min_similarity(mock_get_connection):
    """When min_similarity is set, results below threshold are excluded."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
        ("id-1", "org/r", "p.py", "function", "f", 1, 2, 0.9),
        ("id-2", "org/r", "p.py", "function", "g", 3, 4, 0.5),
    ]

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor

    results = find_similar_chunks(
        _make_embedding(), top_k=10, min_similarity=0.7
    )
    assert len(results) == 1
    assert results[0]["id"] == "id-1"


@patch("store.vectors.get_connection")
def test_get_chunk_embedding_returns_none_when_missing(mock_get_connection):
    """get_chunk_embedding returns None when chunk has no embedding."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor

    assert get_chunk_embedding("missing") is None


@patch("store.vectors.get_connection")
def test_get_chunk_embedding_parses_vector_string(mock_get_connection):
    """get_chunk_embedding parses pgvector text representation into list of floats."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()
    # pgvector returns vector as string like '[0.1,0.2,0.3,...]'
    mock_cursor.fetchone.return_value = (
        "[0.1,0.2," + ",".join("0.0" for _ in range(EMBEDDING_DIM - 2)) + "]",
    )

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor

    result = get_chunk_embedding("some-id")
    assert result is not None
    assert len(result) == EMBEDDING_DIM
    assert result[0] == 0.1
    assert result[1] == 0.2
