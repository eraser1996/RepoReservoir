# ReservoirAI

Organizational memory for AI-native engineering.

ReservoirAI indexes merged PR code, chunks it into meaningful units, computes content hashes, and surfaces cross-repo duplication and capability usage through a FastAPI backend and Next.js dashboard.

---

## Why this project exists

Engineering orgs repeatedly re-implement the same logic across repositories, especially with AI-assisted coding. ReservoirAI provides an initial “organizational memory” layer by answering:

- Where is logic duplicated across repos?
- Which capabilities are implemented in multiple places?
- How much duplication exists at the chunk level?

Current pilot wedge:

- GitHub App webhook ingestion for merged PRs
- File/chunk persistence in PostgreSQL
- Hash-based duplicate clustering
- Dashboard views for org metrics, duplicate explorer, and capability summary

Current execution mode (Week 1-3 follow-up sprint):

- Reliability over new feature surface area
- Deterministic ingestion scope (code-only files)
- Actionable duplicate insights for one pilot GitHub org

---

## Architecture at a glance

### Components

- **Backend**: FastAPI (`backend/app/main.py`)
- **Ingestion**: GitHub App webhook + GitHub API client (`backend/github/`)
- **Chunking**: Python AST chunk parser (`backend/chunking/parser.py`)
- **Storage**: PostgreSQL + `pgvector` extension initialized by schema (`backend/postgres_schema.sql`)
- **Analytics**: SQL aggregations for dashboard endpoints (`backend/store/analytics.py`)
- **Frontend**: Next.js + Tailwind dashboard (`frontend/app/`)

### Data flow

1. GitHub sends `pull_request` webhook events to `POST /webhook`.
2. Backend verifies `X-Hub-Signature-256` with `WEBHOOK_SECRET`.
3. For merged PR events, backend fetches changed files from GitHub.
4. Backend stores raw files in `raw_files`.
5. Parser converts files into chunks:
    - `.py`: top-level `function` and `class` chunks
    - others / parse failures: single `file` chunk fallback
6. Backend computes SHA-256 `content_hash` for each chunk and stores in `chunks`.
7. Dashboard endpoints aggregate metrics and duplicate/capability views.
8. Next.js frontend calls backend endpoints and renders KPI + drill-down tables.

---

## Repository structure

```text
RepoReservoir/
├─ docker-compose.yml
├─ PROJECT_GOAL.md
├─ docs/
│  ├─ setup.md
│  └─ launch.md
├─ backend/
│  ├─ app/
│  │  ├─ config.py
│  │  └─ main.py
│  ├─ github/
│  │  ├─ client.py
│  │  └─ webhook.py
│  ├─ chunking/
│  │  └─ parser.py
│  ├─ store/
│  │  ├─ db.py
│  │  ├─ raw_files.py
│  │  ├─ chunks.py
│  │  └─ analytics.py
│  ├─ tests/
│  ├─ postgres_schema.sql
│  ├─ requirements.txt
│  └─ README.md
└─ frontend/
    ├─ app/
    ├─ components/
    ├─ lib/
    ├─ types/
    ├─ package.json
    └─ Dockerfile
```

---

## Prerequisites

- Python 3.10+ (or equivalent `py` launcher on Windows)
- Docker + Docker Compose (recommended path)
- A GitHub App (for webhook ingestion workflows)

---

## Environment configuration

Create a `.env` in repository root (or provide env vars in your runtime environment).

### Required for webhook ingestion

- `GITHUB_APP_ID`
- `GITHUB_APP_PRIVATE_KEY` (PEM content or file path)
- `WEBHOOK_SECRET`

### Required for database access

Preferred:

- `DATABASE_URL=postgresql://<user>:<pass>@<host>:<port>/<db>`

Fallback (auto-assembled by backend if `DATABASE_URL` is missing):

- `PGHOST`
- `PGPORT`
- `PGUSER`
- `PGPASSWORD`
- `PGDATABASE`

### Frontend service variables

- `NEXT_PUBLIC_BACKEND_API_URL` (default `http://localhost:8000`)
- `NEXT_PUBLIC_BACKEND_DOCS_URL` (browser-reachable docs host, usually `http://localhost:8000`)

> Note: The Next.js dashboard calls the backend from the browser, so both API and docs URLs should be host-reachable (typically `http://localhost:8000`).

---

## Quick start (recommended): Docker Compose

From repository root:

```bash
docker compose up --build
```

Services:

- Backend API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Frontend dashboard: `http://localhost:8501`
- PostgreSQL: `localhost:5432`

Database defaults in Compose:

- DB: `reservoirai`
- User: `reservoir`
- Password: `reservoir`

Schema bootstrap (`backend/postgres_schema.sql`) is auto-applied on first DB startup.

To reset local DB state:

```bash
docker compose down -v
docker compose up --build
```

---

## Local development (without Docker)

### 1) Run backend

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Windows alternative if `python` is unavailable:

```bash
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload
```

Health check:

- `GET http://localhost:8000/health` returns:
    - `status` (`ok` or `degraded`)
    - `database_configured`
    - `database_reachable`
    - `webhook_secret_configured`
    - `github_app_configured`

### 2) Run frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Then open:

- `http://localhost:8501`

The dashboard uses `NEXT_PUBLIC_BACKEND_API_URL` and `NEXT_PUBLIC_BACKEND_DOCS_URL` from environment.

---

## API reference (current MVP)

### Health

- `GET /health`
    - Returns DB + critical config health contract.

### Dashboard endpoints

- `GET /dashboard/org-overview`
    - Returns:
        - `repos_indexed`
        - `chunks_analyzed`
        - `duplication_percent`

- `GET /dashboard/duplicate-clusters?limit=<n>`
    - Returns clusters grouped by `content_hash` where occurrences > 1.
    - `limit` is clamped to `1..500`.

- `GET /dashboard/capability-summary?limit=<n>`
    - Returns capability-oriented usage grouped by chunk `name` (fallback path).
    - `limit` is clamped to `1..1000`.

### Webhook endpoint

- `POST /webhook`
    - Validates `X-Hub-Signature-256` using `WEBHOOK_SECRET`.
    - Processes only merged pull request events (`action=closed` and `pull_request.merged=true`).
    - Non-PR events and unmerged PR events are ignored with `200`.
    - Invalid signature returns `401`.
        - Uses deterministic file filtering:
            - include supported code extensions only
            - exclude docs/vendor paths and binary content
            - emits structured skip reasons per PR run
        - Persists each file transactionally (`raw_files` + `chunks` all-or-nothing).

### Vector endpoints (Week 3)

- `POST /chunks/similar`
    - Similarity search by input `embedding` or existing `chunk_id`.
    - Pilot guardrails:
        - `top_k` defaults to `20`, bounded to `1..50`
        - optional `repo` exact-match filter
        - optional `path_prefix` filter
- `POST /chunks/{chunk_id}/embedding`
    - Stores a precomputed embedding vector (provider-agnostic).
- `POST /chunks/{chunk_id}/embed`
    - Generates embedding from OpenAI and stores it (requires `OPENAI_API_KEY`).

Use interactive API docs:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Database schema summary

`raw_files` table:

- Stores ingested file content per merged PR file.
- Key fields: `repo`, `path`, `commit_sha`, `pr_number`, `content`, `created_at`.

`chunks` table:

- Stores parsed file chunks and hash metadata.
- Key fields: `raw_file_id`, `repo`, `path`, `chunk_type`, `name`,
  `start_line`, `end_line`, `content`, `content_hash`, `created_at`.

Indexes exist for common lookups (`repo`, `commit_sha`, `content_hash`, etc.).

---

## Testing

Backend tests cover parser behavior, chunk hashing/persistence paths, and dashboard API contract.

From `backend/`:

```bash
pytest tests/ -v
```

---

## GitHub App setup (summary)

1. Create GitHub App in GitHub Developer Settings.
2. Set repository permissions:
    - Contents: Read
    - Pull requests: Read
3. Subscribe to `pull_request` webhook event.
4. Configure webhook URL (`<your-backend>/webhook`) and `WEBHOOK_SECRET`.
5. Generate private key and set `GITHUB_APP_PRIVATE_KEY`.
6. Install app on target repository/org.

Full instructions: `docs/setup.md`.

---

## Troubleshooting

### Frontend Swagger link fails with `DNS_PROBE_FINISHED_NXDOMAIN`

Cause:

- `backend` hostname is resolvable only inside Docker network.

Fix:

- Set `NEXT_PUBLIC_BACKEND_API_URL=http://localhost:8000`.
- Set `NEXT_PUBLIC_BACKEND_DOCS_URL=http://localhost:8000`.
- Rebuild frontend if needed:

```bash
docker compose up -d --build frontend
```

### Backend can’t connect to Postgres

- Ensure `DATABASE_URL` or complete `PG*` variables are set.
- If using Compose, ensure DB container is healthy before backend starts.

### Webhook receives but no data appears

- Verify signature secret matches exactly on GitHub and backend.
- Confirm event is merged PR (`closed` + `merged=true`).
- Confirm GitHub App has required permissions and is installed.

---

## Current scope and limitations

This repository currently provides hash-based duplicate detection, vector similarity retrieval, and capability aggregation over ingested chunk metadata.

Not yet implemented in MVP code path:

- LLM summarization/capability labeling agent
- PR comment automation

Week 3 completion checks:

- Manual flow: `POST /ingest/file` → store/generate chunk embedding → `POST /chunks/similar`
- Automated flow: vector API/store tests plus pgvector integration test in `backend/tests/test_vector_integration.py`

Roadmap details remain in `PROJECT_GOAL.md`.

---

## Additional docs

- Setup guide: `docs/setup.md`
- Launch quick reference: `docs/launch.md`
- Backend-specific notes: `backend/README.md`
- Release history: `CHANGELOG.md`

---

## License

No explicit license file is currently present in the repository. Add a `LICENSE` file before public distribution.
