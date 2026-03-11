"""Tests for vector API endpoints: POST /chunks/similar, POST /chunks/{id}/embed."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from store.vectors import EMBEDDING_DIM


def _make_embedding(scale: float = 1.0) -> list[float]:
    return [scale * (i / EMBEDDING_DIM) for i in range(EMBEDDING_DIM)]


def test_chunks_similar_by_embedding_returns_chunks(monkeypatch):
    """POST /chunks/similar with embedding returns similar chunks from find_similar_chunks."""
    def fake_find(embedding, top_k=10, min_similarity=None, **kwargs):
        return [
            {
                "id": "c1",
                "repo": "org/r",
                "path": "p.py",
                "chunk_type": "function",
                "name": "foo",
                "start_line": 1,
                "end_line": 10,
                "similarity": 0.99,
            }
        ]

    monkeypatch.setattr("app.main.find_similar_chunks", fake_find)
    client = TestClient(app)

    response = client.post(
        "/chunks/similar",
        json={"embedding": _make_embedding(), "top_k": 5},
    )

    assert response.status_code == 200
    data = response.json()
    assert "chunks" in data
    assert len(data["chunks"]) == 1
    assert data["chunks"][0]["id"] == "c1"
    assert data["chunks"][0]["similarity"] == 0.99


def test_chunks_similar_by_embedding_wrong_dim_returns_400(monkeypatch):
    """POST /chunks/similar with wrong embedding dimension returns 400."""
    monkeypatch.setattr("app.main.find_similar_chunks", lambda e, top_k=10, min_similarity=None: [])
    client = TestClient(app)
    response = client.post(
        "/chunks/similar",
        json={"embedding": [0.1, 0.2], "top_k": 5},
    )
    assert response.status_code == 400
    assert "dimension" in response.json().get("detail", "").lower()


def test_chunks_similar_by_chunk_id_not_found_returns_404(monkeypatch):
    """POST /chunks/similar with chunk_id that has no embedding returns 404."""
    monkeypatch.setattr("app.main.get_chunk_embedding", lambda cid: None)
    client = TestClient(app)
    response = client.post(
        "/chunks/similar",
        json={"chunk_id": "00000000-0000-0000-0000-000000000001", "top_k": 5},
    )
    assert response.status_code == 404


def test_chunks_similar_by_chunk_id_returns_chunks(monkeypatch):
    """POST /chunks/similar with chunk_id uses that chunk's embedding and returns results."""
    embedding = _make_embedding()
    monkeypatch.setattr("app.main.get_chunk_embedding", lambda cid: embedding)

    def fake_find(emb, top_k=10, min_similarity=None, **kwargs):
        return [{"id": "c2", "repo": "org/r2", "path": "x.py", "chunk_type": "class", "name": "X", "start_line": 1, "end_line": 5, "similarity": 0.88}]

    monkeypatch.setattr("app.main.find_similar_chunks", fake_find)
    client = TestClient(app)
    response = client.post(
        "/chunks/similar",
        json={"chunk_id": "00000000-0000-0000-0000-000000000002", "top_k": 3},
    )
    assert response.status_code == 200
    assert response.json()["chunks"][0]["id"] == "c2"


def test_chunks_similar_neither_embedding_nor_chunk_id_returns_400():
    """POST /chunks/similar with neither embedding nor chunk_id returns 400."""
    client = TestClient(app)
    response = client.post(
        "/chunks/similar",
        json={"top_k": 5},
    )
    assert response.status_code == 400
    assert "exactly one" in response.json().get("detail", "").lower()


def test_chunks_similar_both_embedding_and_chunk_id_returns_400():
    """POST /chunks/similar with both embedding and chunk_id returns 400."""
    client = TestClient(app)
    response = client.post(
        "/chunks/similar",
        json={
            "embedding": _make_embedding(),
            "chunk_id": "00000000-0000-0000-0000-000000000001",
            "top_k": 5,
        },
    )
    assert response.status_code == 400
    assert "exactly one" in response.json().get("detail", "").lower()


def test_chunk_embed_not_found_returns_404(monkeypatch):
    """POST /chunks/{id}/embed when chunk missing returns 404."""
    monkeypatch.setattr("app.main.has_openai_config", lambda: True)
    monkeypatch.setattr("app.main.get_chunk", lambda cid: None)
    client = TestClient(app)
    response = client.post(
        "/chunks/00000000-0000-0000-0000-000000000001/embed",
        json={},
    )
    assert response.status_code == 404


def test_chunk_embed_no_openai_key_returns_503(monkeypatch):
    """POST /chunks/{id}/embed when OPENAI_API_KEY not set returns 503."""
    monkeypatch.setattr("app.main.has_openai_config", lambda: False)
    monkeypatch.setattr(
        "app.main.get_chunk",
        lambda cid: {"id": cid, "content": "def foo(): pass", "repo": "r", "path": "p", "chunk_type": "function", "name": "foo", "start_line": 1, "end_line": 2},
    )
    client = TestClient(app)
    response = client.post(
        "/chunks/00000000-0000-0000-0000-000000000001/embed",
        json={},
    )
    assert response.status_code == 503


def test_chunk_embed_success_returns_stored(monkeypatch):
    """POST /chunks/{id}/embed with valid chunk and OpenAI configured returns 200 and stored true."""
    chunk_id = "00000000-0000-0000-0000-000000000001"
    monkeypatch.setattr("app.main.has_openai_config", lambda: True)
    monkeypatch.setattr("app.main.EMBEDDING_SCOPE_ENFORCED", False)
    monkeypatch.setattr(
        "app.main.get_chunk",
        lambda cid: {"id": cid, "content": "def foo(): pass", "repo": "r", "path": "p", "chunk_type": "function", "name": "foo", "start_line": 1, "end_line": 2} if cid == chunk_id else None,
    )
    monkeypatch.setattr("app.main.embed_text", lambda t: [0.1] * EMBEDDING_DIM)
    monkeypatch.setattr("app.main.update_chunk_embedding", lambda cid, emb: True)
    client = TestClient(app)
    response = client.post(f"/chunks/{chunk_id}/embed", json={})
    assert response.status_code == 200
    assert response.json()["chunk_id"] == chunk_id
    assert response.json()["stored"] is True


def test_chunk_store_embedding_not_found_returns_404(monkeypatch):
    """POST /chunks/{id}/embedding returns 404 when chunk is missing."""
    monkeypatch.setattr("app.main.get_chunk", lambda cid: None)
    client = TestClient(app)
    response = client.post(
        "/chunks/00000000-0000-0000-0000-000000000001/embedding",
        json={"embedding": [0.1] * EMBEDDING_DIM},
    )
    assert response.status_code == 404


def test_chunk_store_embedding_wrong_dim_returns_400(monkeypatch):
    """POST /chunks/{id}/embedding returns 400 for invalid dimensions."""
    chunk_id = "00000000-0000-0000-0000-000000000001"
    monkeypatch.setattr("app.main.get_chunk", lambda cid: {"id": chunk_id})
    client = TestClient(app)
    response = client.post(
        f"/chunks/{chunk_id}/embedding",
        json={"embedding": [0.1, 0.2]},
    )
    assert response.status_code == 400
    assert "dimension" in response.json().get("detail", "").lower()


def test_chunk_store_embedding_success(monkeypatch):
    """POST /chunks/{id}/embedding stores caller-provided embedding."""
    chunk_id = "00000000-0000-0000-0000-000000000001"
    monkeypatch.setattr("app.main.get_chunk", lambda cid: {"id": chunk_id})
    monkeypatch.setattr("app.main.update_chunk_embedding", lambda cid, emb: True)
    client = TestClient(app)
    response = client.post(
        f"/chunks/{chunk_id}/embedding",
        json={"embedding": [0.1] * EMBEDDING_DIM},
    )
    assert response.status_code == 200
    assert response.json()["chunk_id"] == chunk_id
    assert response.json()["stored"] is True
