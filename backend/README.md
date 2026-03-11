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

#### Optional scope (allowlist) in Docker Compose

To restrict ingestion and embedding to specific repos and path prefixes, set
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
- Ingest full repo (no webhook): `POST http://localhost:8000/ingest/repo` (body: `repo`, `commit_sha`, `files`: list of `{path, content}`) — upload many files in one request; returns per-file results
- Ingest full repo by path: `POST http://localhost:8000/ingest/repo-from-path` (body: `repo`, `path`, optional `commit_sha`) — API reads from server path; requires `INGEST_REPO_BASE_PATH` and path under that base; package/dependency dirs are excluded

#### Ingest a local repo (e.g. budget app)

From `backend/` (with the API running and `DATABASE_URL` set):

```bash
python scripts/ingest_repo.py --repo budgetApp --repo-dir "C:\Users\Gavin\budgetApp" --api-base http://localhost:8000
```

The script builds one payload and calls `POST /ingest/repo` (full repo in one request). Options: `--repo-dir` (required), `--repo` (default: `budgetApp`), `--api-base` (default: `http://localhost:8000`), `--dry-run` (list files only).

Included: `.ts`, `.html`, `.scss`, `.css`, `.js`, `.json`. Skipped: `node_modules`, `.git`, `dist`, `.angular`, `android`, `ios`, etc.

#### Ingest by path (API reads from disk)

To use `POST /ingest/repo-from-path`, set `INGEST_REPO_BASE_PATH` to an allowed base directory on the server, mount your repo into the container under that base, then send the path in the request. Example with Docker Compose: set `INGEST_REPO_BASE_PATH=/data/repos` and set `INGEST_REPO1_HOST_PATH` (and optionally `INGEST_REPO2_HOST_PATH`) in `.env`, then call `POST /ingest/repo-from-path` with body `{"repo": "budgetApp", "path": "/data/repos/repo1"}` (or `/data/repos/repo2`). Package and dependency directories (e.g. `node_modules`, `vendor`, `venv`) are never ingested.

Set `DATABASE_URL` (or PG env vars) in `.env` before running locally. Set `OPENAI_API_KEY` to use the chunk embedding endpoint.

### CORS for local UI

The backend allows local frontend origins by default:

- `http://localhost:3000`
- `http://127.0.0.1:3000`
- `http://localhost:8501`
- `http://127.0.0.1:8501`

Override with `CORS_ALLOW_ORIGINS` (comma-separated) when your UI runs on a different host/port.

PowerShell example:

```powershell
$env:CORS_ALLOW_ORIGINS = "http://localhost:8501,http://localhost:3000"
```

### Structured logging contract

Backend logs support JSON output for structured logging.

- `LOG_FORMAT=json` emits one JSON object per line.
- `LOG_LEVEL=INFO` (or `DEBUG`, `WARNING`, etc.) controls verbosity.

JSON log fields include `timestamp`, `level`, `logger`, `message`, plus
context keys from `extra={...}` (for example: `repo`, `pr_number`,
`skip_reasons`, `chunk_id`).

### Embedding guardrails

`POST /chunks/{chunk_id}/embed` enforces runtime controls:

- scope checks (repo allowlist and path exclusions)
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

From `backend/` you can generate repeatable baseline and golden run metrics using the sample datasets in `backend/samples/`:

```bash
python scripts/pilot_baseline_runner.py \
	--dataset samples/baseline-dataset.sample.json \
	--api-base http://localhost:8000 \
	--webhook-secret "$WEBHOOK_SECRET" \
	--label baseline \
	--output samples/baseline-report.sample.json
```

Then compare a golden run against baseline:

```bash
python scripts/pilot_baseline_runner.py \
	--dataset samples/golden-dataset.sample.json \
	--api-base http://localhost:8000 \
	--webhook-secret "$WEBHOOK_SECRET" \
	--baseline-report samples/baseline-report.sample.json \
	--gate-config samples/golden-gate.sample.json \
	--fail-on-gate \
	--label golden \
	--output samples/golden-report.sample.json
```

### Organization report (CLI)

With the backend running, you can print an organization capability report from the command line.

From repo root:

```bash
python -m backend scan --api-base http://localhost:8000
```

From `backend/`:

```bash
python cli.py scan --api-base http://localhost:8000
```

Optional: `--limit-clusters` (default 100) and `--limit-capabilities` (default 200) control how many duplicate clusters and capabilities are fetched. The report shows repositories analyzed, files and functions, top reused capabilities, duplicate clusters, AI generation signals (heuristic), and org duplication rate.

### Baseline/golden (CLI)

The same baseline and golden dataset instrumentation can be run via the CLI.

From repo root:

```bash
python -m backend pilot --dataset backend/samples/baseline-dataset.sample.json --api-base http://localhost:8000 --label baseline --output backend/samples/baseline-report.local.json
```

Golden run with gate (from repo root):

```bash
python -m backend pilot --dataset backend/samples/golden-dataset.sample.json --api-base http://localhost:8000 --baseline-report backend/samples/baseline-report.local.json --gate-config backend/samples/golden-gate.sample.json --fail-on-gate --label golden --output backend/samples/golden-report.local.json
```

From `backend/`: use `python cli.py pilot ...` with the same options (e.g. `--dataset samples/baseline-dataset.sample.json --output samples/baseline-report.local.json`). Optional: `--webhook-secret` when the dataset includes webhook payloads.

### Insight report (CLI)

Generate the insight report markdown from baseline and/or golden report JSON. The default template is `backend/templates/insight-report.template.md`.

From repo root:

```bash
python -m backend report --baseline-report backend/samples/baseline-report.local.json --golden-report backend/samples/golden-report.local.json --output backend/samples/insight-report.md
```

Provide at least one of `--baseline-report` or `--golden-report`. Use `--template` to override the default template path; omit `--output` to print to stdout.

### Migrations (existing DBs)

On backend startup, the service now runs idempotent schema convergence for vector support:

- `create extension if not exists vector`
- `alter table chunks add column if not exists embedding vector(1536)`
- `create index if not exists chunks_embedding_hnsw ...`

Manual migration is still available if needed:

```bash
docker exec -i reservoir-db psql -U reservoir -d reservoirai < backend/migrations/001_add_chunks_embedding.sql
```

See the root [README.md](../README.md) for full setup and environment configuration.
