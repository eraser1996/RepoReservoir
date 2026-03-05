# ReservoirAI backend

Python FastAPI service: GitHub App webhook, fetch changed files on PR merge,
store raw files and chunks in PostgreSQL.

## Run

### Option 1: Docker Compose (recommended)

From repo root:

```bash
docker compose up --build
```

- API health: `GET http://localhost:8000/health`
- PostgreSQL: `localhost:5432`

#### Pilot scope freeze in Docker Compose

To enforce pilot org/repo allowlists during webhook ingestion, set
`PILOT_SCOPE_CONFIG_PATH` to a file path inside the backend container.

This repository includes `backend/pilot-scope.sample.json`, which is copied to
`/app/pilot-scope.sample.json` in the backend image.

PowerShell example from repo root:

```powershell
$env:WEBHOOK_SECRET = "your-webhook-secret"
$env:PILOT_SCOPE_CONFIG_PATH = "/app/pilot-scope.sample.json"
docker compose up -d --build backend
```

If you provide your own scope file, place it under `backend/` (or mount it)
and set `PILOT_SCOPE_CONFIG_PATH` to the corresponding in-container path.

### Option 2: Local Python process

From this directory (`backend/`):

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Health: `GET http://localhost:8000/health`
- Webhook: `POST http://localhost:8000/webhook` (with GitHub signature)
- Dashboard overview: `GET http://localhost:8000/dashboard/org-overview`
- Dashboard duplicates: `GET http://localhost:8000/dashboard/duplicate-clusters`
- Dashboard capabilities: `GET http://localhost:8000/dashboard/capability-summary`
- Similar chunks: `POST http://localhost:8000/chunks/similar` (body: `embedding` or `chunk_id`, plus `top_k`)
- Store precomputed embedding: `POST http://localhost:8000/chunks/{chunk_id}/embedding` (provider-agnostic)
- Store chunk embedding: `POST http://localhost:8000/chunks/{chunk_id}/embed` (requires `OPENAI_API_KEY`)
- Ingest one file (no webhook): `POST http://localhost:8000/ingest/file` (body: `repo`, `path`, `content`, optional `commit_sha`) — for testing chunking and vectors without GitHub

Set `DATABASE_URL` (or PG env vars) in `.env` before running locally. Set `OPENAI_API_KEY` to use the chunk embedding endpoint.

### Structured logging contract

Backend logs support JSON output for pilot operations.

- `LOG_FORMAT=json` emits one JSON object per line.
- `LOG_LEVEL=INFO` (or `DEBUG`, `WARNING`, etc.) controls verbosity.

JSON log fields include `timestamp`, `level`, `logger`, `message`, plus
context keys from `extra={...}` (for example: `repo`, `pr_number`,
`skip_reasons`, `chunk_id`).

### Embedding guardrails (pilot)

`POST /chunks/{chunk_id}/embed` enforces runtime controls:

- pilot scope checks (repo allowlist and path exclusions)
- max text length guardrail
- request rate interval guardrail
- max concurrent embedding requests
- daily embedding request budget

Environment variables:

- `EMBEDDING_SCOPE_ENFORCED` (default: `true`)
- `EMBEDDING_MAX_TEXT_CHARS` (default: `8191`)
- `EMBEDDING_MIN_INTERVAL_MS` (default: `0`)
- `EMBEDDING_MAX_CONCURRENT` (default: `2`)
- `EMBEDDING_MAX_REQUESTS_PER_DAY` (default: `500`)

### Baseline and golden dataset instrumentation

From `backend/` you can generate repeatable pilot-readiness metrics:

```bash
python scripts/pilot_baseline_runner.py \
	--dataset ../docs/pilot/baseline-dataset.sample.json \
	--api-base http://localhost:8000 \
	--webhook-secret "$WEBHOOK_SECRET" \
	--label baseline \
	--output ../docs/pilot/baseline-report.sample.json
```

Then compare a golden run against baseline:

```bash
python scripts/pilot_baseline_runner.py \
	--dataset ../docs/pilot/golden-dataset.sample.json \
	--api-base http://localhost:8000 \
	--webhook-secret "$WEBHOOK_SECRET" \
	--baseline-report ../docs/pilot/baseline-report.sample.json \
	--gate-config ../docs/pilot/golden-gate.sample.json \
	--fail-on-gate \
	--label golden \
	--output ../docs/pilot/golden-report.sample.json
```

See `../docs/pilot/README.md` for dataset structure and report fields.

### Migrations (existing DBs)

On backend startup, the service now runs idempotent schema convergence for vector support:

- `create extension if not exists vector`
- `alter table chunks add column if not exists embedding vector(1536)`
- `create index if not exists chunks_embedding_hnsw ...`

Manual migration is still available if needed:

```bash
docker exec -i reservoir-db psql -U reservoir -d reservoirai < backend/migrations/001_add_chunks_embedding.sql
```

See [../docs/setup.md](../docs/setup.md) for full setup.
