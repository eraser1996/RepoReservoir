"""Minimal embedding generation (OpenAI). Replace with BYOM adapter in Week 4."""

from app.config import OPENAI_API_KEY, has_openai_config
from store.vectors import EMBEDDING_DIM


def embed_text(text: str) -> list[float]:
    """
    Return embedding vector for text using OpenAI text-embedding-3-small (1536 dims).
    Raises ValueError if OPENAI_API_KEY is not set.
    """
    if not has_openai_config():
        raise ValueError("OPENAI_API_KEY is not set; cannot generate embeddings.")
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    resp = client.embeddings.create(
        model="text-embedding-3-small",
        input=text[:8191] if text else " ",  # model limit
    )
    vec = resp.data[0].embedding
    if len(vec) != EMBEDDING_DIM:
        raise ValueError(
            f"Expected embedding dimension {EMBEDDING_DIM}, got {len(vec)}"
        )
    return vec
