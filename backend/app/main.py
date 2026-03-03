"""ReservoirAI backend — FastAPI app."""
import logging

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.config import WEBHOOK_SECRET
from github.webhook import verify_signature, is_pr_merged_event, handle_pr_merged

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

    status: str = Field(..., example="ok", description="Always 'ok' when the service is up.")


class WebhookErrorResponse(BaseModel):
    """Returned when webhook signature is invalid."""

    error: str = Field(..., example="Invalid signature")


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check",
    description="Returns service status. Use this to verify the API is running.",
)
def health() -> dict:
    return {"status": "ok"}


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
    import asyncio
    asyncio.create_task(handle_pr_merged(payload))
    return Response(status_code=200)
