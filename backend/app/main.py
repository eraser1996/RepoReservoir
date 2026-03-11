"""ReservoirAI backend — FastAPI app."""
import asyncio
import logging
import threading
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from fastapi import HTTPException

from app.config import (
    EMBEDDING_MAX_CONCURRENT,
    EMBEDDING_MAX_REQUESTS_PER_DAY,
    EMBEDDING_MAX_TEXT_CHARS,
    EMBEDDING_MIN_INTERVAL_MS,
    EMBEDDING_SCOPE_ENFORCED,
    CORS_ALLOW_ORIGINS,
    GITHUB_APP_ID,
    GITHUB_APP_PRIVATE_KEY,
    INGEST_REPO_BASE_PATH,
    LOG_FORMAT,
    LOG_LEVEL,
    WEBHOOK_SECRET,
    has_database_config,
    is_path_excluded_by_pilot_scope,
    is_repo_in_pilot_scope,
    has_openai_config,
)
from app.ingest_collect import collect_files
from app.logging_setup import configure_logging
from embedding import embed_text
from github.webhook import verify_signature, is_pr_merged_event, handle_pr_merged
from store.analytics import (
    get_capability_summary,
    get_duplicate_clusters,
    get_org_overview_metrics,
)
from store.chunks import get_chunk, save_raw_file_with_chunks
from store.db import ensure_vector_schema, get_connection
from store.vectors import (
    EMBEDDING_DIM,
    find_similar_chunks,
    get_chunk_embedding,
    update_chunk_embedding,
)

configure_logging(level=LOG_LEVEL, log_format=LOG_FORMAT)
logger = logging.getLogger(__name__)

_embedding_semaphore = threading.BoundedSemaphore(EMBEDDING_MAX_CONCURRENT)
_embedding_guardrails_lock = threading.Lock()
_last_embedding_request_at = 0.0
_embedding_request_day = datetime.now(UTC).date()
_embedding_requests_today = 0


def _enforce_embedding_guardrails(chunk: dict, text: str) -> None:
    """Apply pilot embedding limits for scope, rate, and daily request budget."""
    global _last_embedding_request_at
    global _embedding_request_day
    global _embedding_requests_today

    if EMBEDDING_SCOPE_ENFORCED:
        in_scope, scope_reason = is_repo_in_pilot_scope(chunk["repo"])
        if not in_scope:
            raise HTTPException(
                status_code=403,
                detail=f"Embedding blocked for repo outside pilot scope: {scope_reason}",
            )
        if is_path_excluded_by_pilot_scope(chunk["path"]):
            raise HTTPException(
                status_code=403,
                detail="Embedding blocked for path excluded by pilot scope.",
            )

    if len(text) > EMBEDDING_MAX_TEXT_CHARS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Embedding text exceeds max length "
                f"({EMBEDDING_MAX_TEXT_CHARS} characters)."
            ),
        )

    with _embedding_guardrails_lock:
        now = time.time()
        today = datetime.now(UTC).date()

        if today != _embedding_request_day:
            _embedding_request_day = today
            _embedding_requests_today = 0

        if _embedding_requests_today >= EMBEDDING_MAX_REQUESTS_PER_DAY:
            raise HTTPException(
                status_code=429,
                detail="Embedding daily request budget reached.",
            )

        min_interval_seconds = EMBEDDING_MIN_INTERVAL_MS / 1000.0
        wait_seconds = (_last_embedding_request_at + min_interval_seconds) - now
        if wait_seconds > 0:
            raise HTTPException(
                status_code=429,
                detail=(
                    "Embedding rate limit reached. "
                    f"Retry in {int(wait_seconds * 1000)} ms."
                ),
            )

        _last_embedding_request_at = now
        _embedding_requests_today += 1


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Response/request schemas (for Swagger UI) ---


class HealthResponse(BaseModel):
    """Service health check."""

    status: str = Field(
        ...,
        description="Overall status. 'ok' when DB/config checks pass.",
        json_schema_extra={"example": "ok"},
    )
    database_configured: bool = Field(..., json_schema_extra={"example": True})
    database_reachable: bool = Field(..., json_schema_extra={"example": True})
    webhook_secret_configured: bool = Field(
        ...,
        json_schema_extra={"example": True},
    )
    github_app_configured: bool = Field(
        ...,
        json_schema_extra={"example": True},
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
    files_analyzed: int = Field(0, json_schema_extra={"example": 4312})
    functions_detected: int = Field(0, json_schema_extra={"example": 8904})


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
    top_k: int = Field(20, ge=1, le=50, description="Maximum number of results.")
    min_similarity: float | None = Field(
        None,
        ge=0,
        le=1,
        description="Optional minimum cosine similarity (0–1).",
    )
    repo: str | None = Field(
        None,
        description="Optional repo filter (exact match, e.g. org/repo).",
    )
    path_prefix: str | None = Field(
        None,
        description="Optional path prefix filter (e.g. src/services).",
    )


def _is_database_reachable() -> bool:
    """Run a lightweight DB probe for /health contract."""
    if not has_database_config():
        return False
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("select 1")
                cursor.fetchone()
        return True
    except Exception:
        return False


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
    database_configured = has_database_config()
    database_reachable = _is_database_reachable()
    webhook_secret_configured = bool(WEBHOOK_SECRET)
    github_app_configured = bool(GITHUB_APP_ID and GITHUB_APP_PRIVATE_KEY)

    status = "ok"
    if not (
        database_configured
        and database_reachable
        and webhook_secret_configured
        and github_app_configured
    ):
        status = "degraded"

    return {
        "status": status,
        "database_configured": database_configured,
        "database_reachable": database_reachable,
        "webhook_secret_configured": webhook_secret_configured,
        "github_app_configured": github_app_configured,
    }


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


class IngestRepoFileItem(BaseModel):
    """One file in a full-repo ingest."""

    path: str = Field(..., description="File path in repo, e.g. src/foo.py.")
    content: str = Field(..., description="Raw file content.")


class IngestRepoRequest(BaseModel):
    """Ingest a full repo: same pipeline as /ingest/file for each file."""

    repo: str = Field(..., description="Repo full name, e.g. org/repo.")
    commit_sha: str = Field("ingest", description="Commit ref for this ingest (default: ingest).")
    files: list[IngestRepoFileItem] = Field(..., description="List of path + content to ingest.")


class IngestRepoFileResult(BaseModel):
    """Result for one file in a full-repo ingest."""

    path: str = Field(..., description="File path.")
    ok: bool = Field(..., description="Whether ingest succeeded.")
    raw_file_id: str | None = Field(None, description="ID of the raw_files row if ok.")
    chunk_ids: list[str] = Field(default_factory=list, description="IDs of created chunks if ok.")
    error: str | None = Field(None, description="Error message if not ok.")


class IngestRepoResponse(BaseModel):
    """Result of ingesting a full repo."""

    ingested: int = Field(..., description="Number of files ingested successfully.")
    failed: int = Field(..., description="Number of files that failed.")
    results: list[IngestRepoFileResult] = Field(..., description="Per-file results.")


class IngestRepoFromPathRequest(BaseModel):
    """Ingest a full repo by server path: API reads from disk."""

    repo: str = Field(..., description="Repo full name, e.g. org/repo.")
    path: str = Field(..., description="Server filesystem path to repo root (must be under INGEST_REPO_BASE_PATH).")
    commit_sha: str = Field("ingest", description="Commit ref for this ingest (default: ingest).")


class IngestRepoPathsResponse(BaseModel):
    """Available server paths for path-based ingest."""

    base: str = Field(..., description="Resolved INGEST_REPO_BASE_PATH.")
    paths: list[str] = Field(..., description="Absolute paths of top-level subdirectories under base.")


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
    raw_id, chunk_ids = save_raw_file_with_chunks(
        repo=body.repo,
        path=body.path,
        commit_sha=body.commit_sha,
        pr_number=0,
        content=body.content,
    )
    if not raw_id:
        raise HTTPException(status_code=500, detail="Failed to ingest file.")
    return {"raw_file_id": raw_id, "chunk_ids": chunk_ids}


@app.post(
    "/ingest/repo",
    response_model=IngestRepoResponse,
    tags=["Ingest"],
    summary="Ingest full repo (no webhook)",
    description=(
        "Ingest multiple files in one request. Same pipeline as /ingest/file per file. "
        "Returns per-file results; individual failures do not stop the rest."
    ),
)
def ingest_repo(body: IngestRepoRequest) -> dict:
    """Ingest all given files and return per-file results."""
    ingested = 0
    failed = 0
    results: list[dict] = []
    for item in body.files:
        raw_id, chunk_ids = save_raw_file_with_chunks(
            repo=body.repo,
            path=item.path,
            commit_sha=body.commit_sha,
            pr_number=0,
            content=item.content,
        )
        if raw_id is not None:
            ingested += 1
            results.append({
                "path": item.path,
                "ok": True,
                "raw_file_id": raw_id,
                "chunk_ids": chunk_ids,
                "error": None,
            })
        else:
            failed += 1
            results.append({
                "path": item.path,
                "ok": False,
                "raw_file_id": None,
                "chunk_ids": [],
                "error": "Failed to ingest file.",
            })
    return {"ingested": ingested, "failed": failed, "results": results}


@app.get(
    "/ingest/repo-paths",
    response_model=IngestRepoPathsResponse,
    tags=["Ingest"],
    summary="List available server paths for path-based ingest",
    description=(
        "Returns top-level subdirectories under INGEST_REPO_BASE_PATH. "
        "Use this to discover which mounted directories are available for POST /ingest/repo-from-path. "
        "Returns 503 if INGEST_REPO_BASE_PATH is not configured."
    ),
    responses={
        503: {"description": "INGEST_REPO_BASE_PATH not configured."},
    },
)
def list_ingest_repo_paths() -> dict:
    """List top-level subdirectories under INGEST_REPO_BASE_PATH."""
    if not INGEST_REPO_BASE_PATH:
        raise HTTPException(
            status_code=503,
            detail="Path-based ingest is not configured (set INGEST_REPO_BASE_PATH).",
        )
    base = Path(INGEST_REPO_BASE_PATH).resolve()
    if not base.is_dir():
        raise HTTPException(
            status_code=503,
            detail="INGEST_REPO_BASE_PATH is not a valid directory.",
        )
    paths = sorted(str(p) for p in base.iterdir() if p.is_dir())
    return {"base": str(base), "paths": paths}


@app.post(
    "/ingest/repo-from-path",
    response_model=IngestRepoResponse,
    tags=["Ingest"],
    summary="Ingest full repo from server path (no webhook)",
    description=(
        "Ingest a repository by server filesystem path. The API reads the directory, "
        "collects files (excluding package/dependency dirs), and runs the same pipeline as /ingest/file per file. "
        "Requires INGEST_REPO_BASE_PATH to be set; the given path must resolve to a directory under that base. "
        "Returns per-file results; individual failures do not stop the rest."
    ),
    responses={
        400: {"description": "Path is not a directory or invalid."},
        403: {"description": "Path is outside allowed base."},
        404: {"description": "Path does not exist."},
        503: {"description": "INGEST_REPO_BASE_PATH not configured."},
    },
)
def ingest_repo_from_path(body: IngestRepoFromPathRequest) -> dict:
    """Ingest all files under the given server path; return same shape as POST /ingest/repo."""
    if not INGEST_REPO_BASE_PATH:
        raise HTTPException(
            status_code=503,
            detail="Path-based ingest is not configured (set INGEST_REPO_BASE_PATH).",
        )
    base = Path(INGEST_REPO_BASE_PATH).resolve()
    if not base.is_dir():
        raise HTTPException(
            status_code=503,
            detail="INGEST_REPO_BASE_PATH is not a valid directory.",
        )
    repo_root = Path(body.path).resolve()
    if not repo_root.exists():
        raise HTTPException(status_code=404, detail="Path does not exist.")
    if not repo_root.is_dir():
        raise HTTPException(status_code=400, detail="Path is not a directory.")
    try:
        repo_root.relative_to(base)
    except ValueError:
        raise HTTPException(
            status_code=403,
            detail="Path is outside allowed base (INGEST_REPO_BASE_PATH).",
        )
    file_paths = collect_files(repo_root)
    ingested = 0
    failed = 0
    results: list[dict] = []
    for rel in file_paths:
        path_str = str(rel).replace("\\", "/")
        full = repo_root / rel
        try:
            content = full.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            failed += 1
            results.append({
                "path": path_str,
                "ok": False,
                "raw_file_id": None,
                "chunk_ids": [],
                "error": str(e),
            })
            continue
        raw_id, chunk_ids = save_raw_file_with_chunks(
            repo=body.repo,
            path=path_str,
            commit_sha=body.commit_sha,
            pr_number=0,
            content=content,
        )
        if raw_id is not None:
            ingested += 1
            results.append({
                "path": path_str,
                "ok": True,
                "raw_file_id": raw_id,
                "chunk_ids": chunk_ids,
                "error": None,
            })
        else:
            failed += 1
            results.append({
                "path": path_str,
                "ok": False,
                "raw_file_id": None,
                "chunk_ids": [],
                "error": "Failed to ingest file.",
            })
    return {"ingested": ingested, "failed": failed, "results": results}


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
        logger.info("Ignoring non-pull_request webhook event", extra={"event": event})
        return Response(status_code=200)

    payload = await request.json()
    if not is_pr_merged_event(payload):
        logger.info("Ignoring non-merged pull_request webhook event")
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
        embedding,
        top_k=body.top_k,
        min_similarity=body.min_similarity,
        repo=body.repo,
        path_prefix=body.path_prefix,
        exclude_chunk_id=body.chunk_id,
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

    _enforce_embedding_guardrails(chunk=chunk, text=text)

    acquired = _embedding_semaphore.acquire(blocking=False)
    if not acquired:
        raise HTTPException(
            status_code=429,
            detail="Embedding concurrency limit reached.",
        )

    try:
        embedding = embed_text(text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        _embedding_semaphore.release()

    stored = update_chunk_embedding(chunk_id, embedding)
    logger.info(
        "Stored embedding for chunk",
        extra={
            "chunk_id": chunk_id,
            "repo": chunk["repo"],
            "path": chunk["path"],
            "stored": stored,
        },
    )
    return {"chunk_id": chunk_id, "stored": stored}
