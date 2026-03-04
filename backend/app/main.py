"""ReservoirAI backend — FastAPI app."""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from fastapi import HTTPException

from app.config import has_openai_config, WEBHOOK_SECRET
from embedding import embed_text
from github.webhook import verify_signature, is_pr_merged_event, handle_pr_merged
from store.analytics import (
    get_capability_summary,
    get_duplicate_clusters,
    get_org_overview_metrics,
)
from store.chunks import get_chunk, save_chunks_for_file
from store.db import ensure_vector_schema
from store.raw_files import save_raw_file
from store.vectors import (
    EMBEDDING_DIM,
    find_similar_chunks,
    get_chunk_embedding,
    update_chunk_embedding,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def app_lifespan(_: FastAPI):
    """Ensure vector schema is present for older database volumes."""
    try:
        ensure_vector_schema()
        logger.info("Vector schema convergence finished.")
    except Exception as error:  # pragma: no cover - startup diagnostics
        logger.exception("Failed to converge vector schema: %s", error)
        raise
    yield

# --- OpenAPI / Swagger UI metadata ---
app = FastAPI(
    title="ReservoirAI API",
    description=(
        "Organizational memory for AI-native engineering. "
        "Cross-repo duplicate and capability detection for GitHub orgs. "
        "Use the **Swagger UI** below to explore and try endpoints."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=app_lifespan,
)

# --- Response/request schemas (for Swagger UI) ---


class HealthResponse(BaseModel):
    """Service health check."""

    status: str = Field(
        ...,
        description="Always 'ok' when the service is up.",
        json_schema_extra={"example": "ok"},
    )


class WebhookErrorResponse(BaseModel):
    """Returned when webhook signature is invalid."""

    error: str = Field(
        ...,
        json_schema_extra={"example": "Invalid signature"},
    )


class OrgOverviewResponse(BaseModel):
    """Organization-level metrics shown on dashboard tab 1."""

    repos_indexed: int = Field(..., json_schema_extra={"example": 8})
    chunks_analyzed: int = Field(..., json_schema_extra={"example": 1240})
    duplication_percent: float = Field(..., json_schema_extra={"example": 12.4})


class DuplicateLocation(BaseModel):
    """One location where duplicate chunk content appears."""

    repo: str
    path: str
    chunk_type: str
    name: str | None
    start_line: int | None
    end_line: int | None


class DuplicateCluster(BaseModel):
    """A cluster of chunks sharing the same content hash."""

    content_hash: str
    occurrences: int
    repo_count: int
    min_content_length: int
    max_content_length: int
    locations: list[DuplicateLocation]


class DuplicateClustersResponse(BaseModel):
    """Duplicate cluster list payload for dashboard tab 2."""

    clusters: list[DuplicateCluster]


class CapabilitySummaryItem(BaseModel):
    """Capability usage summary item for dashboard tab 3."""

    capability: str
    chunk_type: str
    usage_count: int
    repo_count: int
    repos: list[str]


class CapabilitySummaryResponse(BaseModel):
    """Capability summary payload for dashboard tab 3."""

    capabilities: list[CapabilitySummaryItem]


# --- Vector / similarity schemas ---


class SimilarRequest(BaseModel):
    """Find similar chunks by embedding vector or by chunk id (provide exactly one)."""

    embedding: list[float] | None = Field(
        None,
        description=f"Embedding vector (length {EMBEDDING_DIM}). Omit if using chunk_id.",
    )
    chunk_id: str | None = Field(
        None,
        description="Chunk UUID to use that chunk's stored embedding. Omit if using embedding.",
    )
    top_k: int = Field(10, ge=1, le=100, description="Maximum number of results.")
    min_similarity: float | None = Field(
        None,
        ge=0,
        le=1,
        description="Optional minimum cosine similarity (0–1).",
    )


class SimilarChunkItem(BaseModel):
    """One similar chunk with similarity score."""

    id: str
    repo: str
    path: str
    chunk_type: str
    name: str | None
    start_line: int | None
    end_line: int | None
    similarity: float


class SimilarResponse(BaseModel):
    """List of chunks similar to the query embedding or chunk."""

    chunks: list[SimilarChunkItem]


class EmbedRequest(BaseModel):
    """Optional body for POST /chunks/{chunk_id}/embed."""

    text: str | None = Field(
        None,
        description="Text to embed; if omitted, the chunk's content is used.",
    )


class EmbedResponse(BaseModel):
    """Response after storing an embedding for a chunk."""

    chunk_id: str = Field(..., description="Chunk that was updated.")
    stored: bool = Field(..., description="True if embedding was stored.")


class ManualEmbeddingRequest(BaseModel):
    """Request body for storing a precomputed embedding vector."""

    embedding: list[float] = Field(
        ...,
        description=(
            f"Precomputed embedding vector (length {EMBEDDING_DIM}) "
            "from any model/provider."
        ),
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check",
    description="Returns service status. Use this to verify the API is running.",
)
def health() -> dict:
    return {"status": "ok"}


@app.get(
    "/dashboard/org-overview",
    response_model=OrgOverviewResponse,
    tags=["Dashboard"],
    summary="Organization overview metrics",
    description="Returns repos indexed, total chunks analyzed, and duplication percent.",
)
def dashboard_org_overview() -> dict:
    """Return aggregated organization overview metrics for dashboard UI."""
    return get_org_overview_metrics()


@app.get(
    "/dashboard/duplicate-clusters",
    response_model=DuplicateClustersResponse,
    tags=["Dashboard"],
    summary="Duplicate chunk clusters",
    description="Returns duplicate clusters grouped by chunk content hash.",
)
def dashboard_duplicate_clusters(limit: int = 100) -> dict:
    """Return duplicate clusters used by dashboard duplicate explorer tab."""
    safe_limit = max(1, min(limit, 500))
    return {"clusters": get_duplicate_clusters(limit=safe_limit)}


@app.get(
    "/dashboard/capability-summary",
    response_model=CapabilitySummaryResponse,
    tags=["Dashboard"],
    summary="Capability usage summary",
    description="Returns capability-like usage aggregates based on stored chunk names.",
)
def dashboard_capability_summary(limit: int = 200) -> dict:
    """Return capability usage summary for dashboard capability tab."""
    safe_limit = max(1, min(limit, 1000))
    return {"capabilities": get_capability_summary(limit=safe_limit)}


# --- Ingest (test without webhook) ---


class IngestFileRequest(BaseModel):
    """Ingest a single file: same pipeline as webhook (raw_files + chunks)."""

    repo: str = Field(..., description="Repo full name, e.g. org/repo.")
    path: str = Field(..., description="File path in repo, e.g. src/foo.py.")
    content: str = Field(..., description="Raw file content.")
    commit_sha: str = Field("ingest", description="Commit ref for this ingest (default: ingest).")


class IngestFileResponse(BaseModel):
    """Result of ingesting one file."""

    raw_file_id: str = Field(..., description="ID of the raw_files row.")
    chunk_ids: list[str] = Field(..., description="IDs of created chunks (function/class or file).")


@app.post(
    "/ingest/file",
    response_model=IngestFileResponse,
    tags=["Ingest"],
    summary="Ingest one file (no webhook)",
    description=(
        "Run the same pipeline as the PR webhook for a single file: store raw file, "
        "chunk by language (Python → function/class; others → file), return raw_file_id and chunk_ids. "
        "Use this to test chunking and then POST /chunks/{id}/embed and /chunks/similar without GitHub."
    ),
)
def ingest_file(body: IngestFileRequest) -> dict:
    """Ingest one file and return raw file id and chunk ids."""
    raw_id = save_raw_file(
        repo=body.repo,
        path=body.path,
        commit_sha=body.commit_sha,
        pr_number=0,
        content=body.content,
    )
    if not raw_id:
        raise HTTPException(status_code=500, detail="Failed to save raw file.")
    chunk_ids = save_chunks_for_file(raw_id, body.repo, body.path, body.content)
    return {"raw_file_id": raw_id, "chunk_ids": chunk_ids}


@app.post(
    "/webhook",
    response_model=None,
    tags=["Webhooks"],
    summary="GitHub webhook",
    description=(
        "Receives GitHub webhook events. Validates `X-Hub-Signature-256` and processes "
        "`pull_request` merged events. Other events or invalid signatures get 200 (ignore) or 401."
    ),
    responses={
        200: {"description": "Event accepted or ignored."},
        401: {"description": "Invalid webhook signature.", "model": WebhookErrorResponse},
    },
)
async def webhook(request: Request) -> Response:
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not verify_signature(WEBHOOK_SECRET, body, signature):
        return JSONResponse(status_code=401, content={"error": "Invalid signature"})

    event = request.headers.get("X-GitHub-Event", "")
    if event != "pull_request":
        return Response(status_code=200)

    payload = await request.json()
    if not is_pr_merged_event(payload):
        return Response(status_code=200)

    # Respond immediately, process in background
    asyncio.create_task(handle_pr_merged(payload))
    return Response(status_code=200)


# --- Vector similarity and embedding endpoints ---


@app.post(
    "/chunks/similar",
    response_model=SimilarResponse,
    tags=["Chunks"],
    summary="Find similar chunks",
    description=(
        "Find chunks similar to an embedding vector or to another chunk. "
        "Provide either `embedding` (raw vector) or `chunk_id` (use that chunk's stored embedding)."
    ),
)
def chunks_similar(body: SimilarRequest) -> dict:
    """Return chunks most similar to the given embedding or chunk."""
    if body.chunk_id is not None and body.embedding is not None:
        raise HTTPException(
            status_code=400,
            detail="Provide exactly one of embedding or chunk_id.",
        )
    if body.chunk_id is not None:
        embedding = get_chunk_embedding(body.chunk_id)
        if embedding is None:
            raise HTTPException(
                status_code=404,
                detail="Chunk not found or has no embedding; embed it first with POST /chunks/{id}/embed",
            )
    elif body.embedding is not None:
        if len(body.embedding) != EMBEDDING_DIM:
            raise HTTPException(
                status_code=400,
                detail=f"Embedding must have dimension {EMBEDDING_DIM}.",
            )
        embedding = body.embedding
    else:
        raise HTTPException(
            status_code=400,
            detail="Provide exactly one of embedding or chunk_id.",
        )
    results = find_similar_chunks(
        embedding, top_k=body.top_k, min_similarity=body.min_similarity
    )
    return {"chunks": results}


@app.post(
    "/chunks/{chunk_id}/embedding",
    response_model=EmbedResponse,
    tags=["Chunks"],
    summary="Store precomputed embedding for a chunk",
    description=(
        "Store a precomputed embedding vector for a chunk. "
        "This is provider-agnostic and does not require OPENAI_API_KEY."
    ),
    responses={
        404: {"description": "Chunk not found."},
        400: {"description": "Invalid embedding dimension."},
    },
)
def chunk_store_embedding(chunk_id: str, body: ManualEmbeddingRequest) -> dict:
    """Store a caller-provided embedding vector for an existing chunk."""
    chunk = get_chunk(chunk_id)
    if chunk is None:
        raise HTTPException(status_code=404, detail="Chunk not found.")

    try:
        stored = update_chunk_embedding(chunk_id, body.embedding)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if not stored:
        raise HTTPException(status_code=404, detail="Chunk not found.")

    return {"chunk_id": chunk_id, "stored": True}


@app.post(
    "/chunks/{chunk_id}/embed",
    response_model=EmbedResponse,
    tags=["Chunks"],
    summary="Generate and store embedding for a chunk",
    description=(
        "Generate an embedding for the chunk (or optional request body `text`), "
        "store it, and return. Requires OPENAI_API_KEY."
    ),
    responses={
        404: {"description": "Chunk not found."},
        400: {"description": "OPENAI_API_KEY not set or invalid request."},
    },
)
def chunk_embed(chunk_id: str, body: EmbedRequest | None = None) -> dict:
    """Generate embedding for chunk (or provided text) and store it."""
    if not has_openai_config():
        raise HTTPException(
            status_code=503,
            detail="Embedding service not configured (OPENAI_API_KEY).",
        )
    chunk = get_chunk(chunk_id)
    if chunk is None:
        raise HTTPException(status_code=404, detail="Chunk not found.")
    text = (body.text if body is not None else None) or chunk["content"]
    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Chunk has no content and no text was provided.",
        )
    try:
        embedding = embed_text(text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    stored = update_chunk_embedding(chunk_id, embedding)
    return {"chunk_id": chunk_id, "stored": stored}
