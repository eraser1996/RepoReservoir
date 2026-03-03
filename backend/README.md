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

Set `DATABASE_URL` (or PG env vars) in `.env` before running locally.

See [../docs/setup.md](../docs/setup.md) for full setup.
