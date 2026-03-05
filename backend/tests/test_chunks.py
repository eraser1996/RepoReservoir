"""Tests for store.chunks storage and transactional helpers."""
from unittest.mock import MagicMock, patch

from store.chunks import _content_hash, save_chunks_for_file, save_raw_file_with_chunks


def test_content_hash_stable():
    """Content hash is SHA-256 hex and stable for same content."""
    h = _content_hash("def foo(): pass")
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)
    assert _content_hash("def foo(): pass") == h
    assert _content_hash("def bar(): pass") != h


@patch("store.chunks.get_connection")
def test_save_chunks_for_file_inserts_with_content_hash(mock_get_connection):
    """save_chunks_for_file batch inserts rows with non-null content_hash and correct fields."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.fetchone.side_effect = [("id-1",), ("id-2",)]

    content = '''def a():
    pass

class B:
    pass
'''
    ids = save_chunks_for_file("raw-uuid", "org/repo", "pkg/mod.py", content)

    assert ids == ["id-1", "id-2"]
    assert mock_cursor.execute.call_count == 2

    first_insert_params = mock_cursor.execute.call_args_list[0][0][1]
    second_insert_params = mock_cursor.execute.call_args_list[1][0][1]
    rows = [first_insert_params, second_insert_params]

    assert len(rows) == 2
    for row in rows:
        assert row[0] == "raw-uuid"
        assert row[1] == "org/repo"
        assert row[2] == "pkg/mod.py"
        assert row[8] is not None
        assert len(row[8]) == 64
        assert row[3] in ("function", "class")
        assert row[4] is not None
        assert row[5] is not None
        assert row[6] is not None
        assert row[7] is not None
    names = {r[4] for r in rows}
    assert names == {"a", "B"}
    mock_connection.commit.assert_called_once()


@patch("store.chunks.get_connection")
def test_save_chunks_for_file_fallback_single_chunk(mock_get_connection):
    """Non-Python file produces one file chunk with content_hash set."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.fetchone.return_value = ("id-1",)

    ids = save_chunks_for_file("raw-uuid", "org/repo", "readme.txt", "hello")

    assert len(ids) == 1
    insert_params = mock_cursor.execute.call_args[0][1]
    assert insert_params[3] == "file"
    assert insert_params[4] == "readme.txt"
    assert insert_params[8] is not None
    mock_connection.commit.assert_called_once()


@patch("store.chunks.save_chunks_for_file")
@patch("store.raw_files.save_raw_file")
@patch("store.chunks.get_connection")
def test_save_raw_file_with_chunks_commits_transaction(
    mock_get_connection,
    mock_save_raw,
    mock_save_chunks,
):
    """save_raw_file_with_chunks commits when both inserts succeed."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection

    mock_save_raw.return_value = "raw-id"
    mock_save_chunks.return_value = ["chunk-1", "chunk-2"]

    raw_id, chunk_ids = save_raw_file_with_chunks(
        repo="org/repo",
        path="app.py",
        commit_sha="abc123",
        pr_number=12,
        content="def a():\n    pass\n",
    )

    assert raw_id == "raw-id"
    assert chunk_ids == ["chunk-1", "chunk-2"]
    mock_connection.commit.assert_called_once()
    mock_connection.rollback.assert_not_called()


@patch("store.chunks.save_chunks_for_file")
@patch("store.raw_files.save_raw_file")
@patch("store.chunks.get_connection")
def test_save_raw_file_with_chunks_rolls_back_on_error(
    mock_get_connection,
    mock_save_raw,
    mock_save_chunks,
):
    """save_raw_file_with_chunks rolls back transaction on chunk write failure."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection

    mock_save_raw.return_value = "raw-id"
    mock_save_chunks.side_effect = RuntimeError("chunk insert failure")

    try:
        save_raw_file_with_chunks(
            repo="org/repo",
            path="app.py",
            commit_sha="abc123",
            pr_number=12,
            content="def a():\n    pass\n",
        )
        assert False, "Expected RuntimeError"
    except RuntimeError:
        pass

    mock_connection.rollback.assert_called_once()
