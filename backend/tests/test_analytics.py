"""Tests for analytics store calculations and response shaping."""

from unittest.mock import MagicMock, patch

from store.analytics import (
    get_capability_summary,
    get_duplicate_clusters,
    get_org_overview_metrics,
)


@patch("store.analytics.get_connection")
def test_get_org_overview_metrics_computes_duplication(mock_get_connection):
    """Org overview computes duplication percent from hashed/unique chunks."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.fetchone.return_value = (3, 20, 8, 10, 50, 15)

    result = get_org_overview_metrics()

    assert result["repos_indexed"] == 3
    assert result["chunks_analyzed"] == 20
    assert result["duplication_percent"] == 20.0
    assert result["files_analyzed"] == 50
    assert result["functions_detected"] == 15


@patch("store.analytics.get_connection")
def test_get_duplicate_clusters_groups_locations(mock_get_connection):
    """Duplicate clusters group rows by hash with nested file locations."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = [
        ("hash-a", 2, 2, 10, 30, "org/a", "a.py", "function", "foo", 1, 4),
        ("hash-a", 2, 2, 10, 30, "org/b", "b.py", "function", "foo", 2, 5),
    ]

    result = get_duplicate_clusters(limit=5)

    assert len(result) == 1
    cluster = result[0]
    assert cluster["content_hash"] == "hash-a"
    assert cluster["occurrences"] == 2
    assert cluster["repo_count"] == 2
    assert len(cluster["locations"]) == 2


@patch("store.analytics.get_connection")
def test_get_capability_summary_shapes_rows(mock_get_connection):
    """Capability summary maps SQL rows into typed API payload items."""
    mock_connection_cm = MagicMock()
    mock_connection = MagicMock()
    mock_cursor_cm = MagicMock()
    mock_cursor = MagicMock()

    mock_get_connection.return_value = mock_connection_cm
    mock_connection_cm.__enter__.return_value = mock_connection
    mock_connection.cursor.return_value = mock_cursor_cm
    mock_cursor_cm.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = [
        ("build_index", "function", 6, 2, ["org/a", "org/b"]),
    ]

    result = get_capability_summary(limit=20)

    assert result == [
        {
            "capability": "build_index",
            "chunk_type": "function",
            "usage_count": 6,
            "repo_count": 2,
            "repos": ["org/a", "org/b"],
        }
    ]
