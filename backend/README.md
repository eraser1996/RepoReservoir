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
