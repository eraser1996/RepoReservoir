"""Tests for store.chunks (save_chunks_for_file, content_hash)."""
from unittest.mock import MagicMock, patch

import pytest

from store.chunks import _content_hash, save_chunks_for_file


def test_content_hash_stable():
    """Content hash is SHA-256 hex and stable for same content."""
    h = _content_hash("def foo(): pass")
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)
    assert _content_hash("def foo(): pass") == h
    assert _content_hash("def bar(): pass") != h


@patch("store.chunks._get_client")
def test_save_chunks_for_file_inserts_with_content_hash(mock_get_client):
    """save_chunks_for_file batch inserts rows with non-null content_hash and correct fields."""
    mock_table = MagicMock()
    mock_result = MagicMock()
    mock_result.data = [
        {"id": "id-1"},
        {"id": "id-2"},
    ]
    mock_table.insert.return_value.execute.return_value = mock_result
    mock_client = MagicMock()
    mock_client.table.return_value = mock_table
    mock_get_client.return_value = mock_client

    content = '''def a():
    pass

class B:
    pass
'''
    ids = save_chunks_for_file("raw-uuid", "org/repo", "pkg/mod.py", content)

    assert ids == ["id-1", "id-2"]
    mock_table.insert.assert_called_once()
    rows = mock_table.insert.call_args[0][0]
    assert len(rows) == 2
    for row in rows:
        assert row["raw_file_id"] == "raw-uuid"
        assert row["repo"] == "org/repo"
        assert row["path"] == "pkg/mod.py"
        assert row["content_hash"] is not None
        assert len(row["content_hash"]) == 64
        assert row["chunk_type"] in ("function", "class")
        assert "name" in row
        assert "start_line" in row
        assert "end_line" in row
        assert "content" in row
    names = {r["name"] for r in rows}
    assert names == {"a", "B"}


@patch("store.chunks._get_client")
def test_save_chunks_for_file_fallback_single_chunk(mock_get_client):
    """Non-Python file produces one file chunk with content_hash set."""
    mock_table = MagicMock()
    mock_result = MagicMock()
    mock_result.data = [{"id": "id-1"}]
    mock_table.insert.return_value.execute.return_value = mock_result
    mock_client = MagicMock()
    mock_client.table.return_value = mock_table
    mock_get_client.return_value = mock_client

    ids = save_chunks_for_file("raw-uuid", "org/repo", "readme.txt", "hello")

    assert len(ids) == 1
    rows = mock_table.insert.call_args[0][0]
    assert len(rows) == 1
    assert rows[0]["chunk_type"] == "file"
    assert rows[0]["name"] == "readme.txt"
    assert rows[0]["content_hash"] is not None
