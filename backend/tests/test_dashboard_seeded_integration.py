"""Integration checks for dashboard metrics against seeded database data."""

from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from store.chunks import save_raw_file_with_chunks
from store.db import get_connection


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
def test_dashboard_endpoints_match_seeded_metrics():
    """Seed duplicate data and verify dashboard endpoints return expected signals."""
    suffix = uuid4().hex[:8]
    repo_a = f"seeded-{suffix}/repo-a"
    repo_b = f"seeded-{suffix}/repo-b"
    client = TestClient(app)

    try:
        for repo, path, content in [
            (
                repo_a,
                "src/shared.py",
                "def shared_feature():\n    return 1\n",
            ),
            (
                repo_b,
                "src/shared.py",
                "def shared_feature():\n    return 1\n",
            ),
            (
                repo_a,
                "src/unique.py",
                "def unique_feature():\n    return 2\n",
            ),
        ]:
            raw_id, chunk_ids = save_raw_file_with_chunks(
                repo=repo,
                path=path,
                commit_sha="seeded",
                pr_number=0,
                content=content,
            )
            assert raw_id is not None
            assert len(chunk_ids) == 1

        overview_response = client.get("/dashboard/org-overview")
        assert overview_response.status_code == 200
        overview_payload = overview_response.json()
        assert overview_payload["repos_indexed"] >= 2
        assert overview_payload["chunks_analyzed"] >= 3
        assert overview_payload["duplication_percent"] > 0.0

        duplicates_response = client.get("/dashboard/duplicate-clusters?limit=50")
        assert duplicates_response.status_code == 200
        clusters = duplicates_response.json()["clusters"]
        scoped_clusters = [
            cluster
            for cluster in clusters
            if any(
                location["repo"] in {repo_a, repo_b}
                for location in cluster["locations"]
            )
        ]
        assert scoped_clusters
        assert any(cluster["repo_count"] >= 2 for cluster in scoped_clusters)

        capability_response = client.get("/dashboard/capability-summary?limit=200")
        assert capability_response.status_code == 200
        capabilities = capability_response.json()["capabilities"]
        scoped_capabilities = [
            item
            for item in capabilities
            if repo_a in item["repos"] or repo_b in item["repos"]
        ]
        assert scoped_capabilities
        assert any(item["capability"] == "shared_feature" for item in scoped_capabilities)
    finally:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "delete from chunks where repo like %s",
                    (f"seeded-{suffix}/%",),
                )
                cur.execute(
                    "delete from raw_files where repo like %s",
                    (f"seeded-{suffix}/%",),
                )
            conn.commit()
