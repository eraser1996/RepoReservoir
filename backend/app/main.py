"""ReservoirAI backend — FastAPI app."""
import asyncio
import logging

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.config import WEBHOOK_SECRET
from github.webhook import verify_signature, is_pr_merged_event, handle_pr_merged
from store.analytics import (
    get_capability_summary,
    get_duplicate_clusters,
    get_org_overview_metrics,
)

logging.basicConfig(level=logging.INFO)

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
