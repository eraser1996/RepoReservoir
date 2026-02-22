"""ReservoirAI backend — FastAPI app."""
import logging

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.config import WEBHOOK_SECRET
from github.webhook import verify_signature, is_pr_merged_event, handle_pr_merged

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="ReservoirAI", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/webhook")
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
