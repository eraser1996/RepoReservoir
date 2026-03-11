"""Tests for dashboard API endpoints."""

from fastapi.testclient import TestClient

from app.main import app


def test_org_overview_endpoint(monkeypatch):
    """Org overview endpoint returns analytics payload from store layer."""

    def fake_metrics() -> dict[str, float | int]:
        return {
            "repos_indexed": 3,
            "chunks_analyzed": 42,
            "duplication_percent": 7.5,
            "files_analyzed": 100,
            "functions_detected": 38,
        }

    monkeypatch.setattr("app.main.get_org_overview_metrics", fake_metrics)
    client = TestClient(app)

    response = client.get("/dashboard/org-overview")

    assert response.status_code == 200
    assert response.json() == {
        "repos_indexed": 3,
        "chunks_analyzed": 42,
        "duplication_percent": 7.5,
        "files_analyzed": 100,
        "functions_detected": 38,
    }


def test_duplicate_clusters_endpoint_limit_clamped(monkeypatch):
    """Duplicate clusters endpoint clamps high limit and returns nested rows."""

    captured: dict[str, int] = {}

    def fake_clusters(limit: int = 100):
        captured["limit"] = limit
        return [
            {
                "content_hash": "abc",
                "occurrences": 2,
                "repo_count": 2,
                "min_content_length": 12,
                "max_content_length": 12,
                "locations": [
                    {
                        "repo": "org/a",
                        "path": "a.py",
                        "chunk_type": "function",
                        "name": "foo",
                        "start_line": 1,
                        "end_line": 2,
                    }
                ],
            }
        ]

    monkeypatch.setattr("app.main.get_duplicate_clusters", fake_clusters)
    client = TestClient(app)

    response = client.get("/dashboard/duplicate-clusters?limit=900")

    assert response.status_code == 200
    assert captured["limit"] == 500
    assert response.json()["clusters"][0]["content_hash"] == "abc"


def test_capability_summary_endpoint_limit_floor(monkeypatch):
    """Capability endpoint clamps low limit and returns stable payload."""

    captured: dict[str, int] = {}

    def fake_capabilities(limit: int = 200):
        captured["limit"] = limit
        return [
            {
                "capability": "build_index",
                "chunk_type": "function",
                "usage_count": 6,
                "repo_count": 2,
                "repos": ["org/a", "org/b"],
            }
        ]

    monkeypatch.setattr("app.main.get_capability_summary", fake_capabilities)
    client = TestClient(app)

    response = client.get("/dashboard/capability-summary?limit=0")

    assert response.status_code == 200
    assert captured["limit"] == 1
    assert response.json() == {
        "capabilities": [
            {
                "capability": "build_index",
                "chunk_type": "function",
                "usage_count": 6,
                "repo_count": 2,
                "repos": ["org/a", "org/b"],
            }
        ]
    }


def test_health_endpoint_includes_cors_for_local_ui_origin():
    """Health endpoint should allow cross-origin requests from local UI."""
    client = TestClient(app)

    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:8501"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:8501"
    )