# ReservoirAI setup

**Just want to run the app?** See [launch.md](launch.md) for how to start the backend and frontend.

## GitHub App (Day 1–2)

1. Go to **GitHub → Settings → Developer settings → GitHub Apps** and create a new app.
2. **Permissions:** Repository contents (Read), Pull requests (Read). Optionally Metadata (Read).
3. **Subscribe to:** Pull request (filter for "merged" in code).
4. **Webhook URL:** For local dev use a tunnel (e.g. ngrok): `https://your-ngrok-url/webhook`. For production use your deployed URL + `/webhook`.
5. **Webhook secret:** Generate and set in `.env` as `WEBHOOK_SECRET`.
6. **Private key:** Generate and download. Put the PEM content in `.env` as `GITHUB_APP_PRIVATE_KEY`, or set the path to the `.pem` file.
7. **Install the app** on a test org or user repo.

## Environment

Copy `.env.example` to `.env` and fill in:

- `GITHUB_APP_ID` — from the GitHub App general page
- `GITHUB_APP_PRIVATE_KEY` — PEM string or path to `.pem`
- `WEBHOOK_SECRET` — webhook secret from the app
- `DATABASE_URL` — PostgreSQL connection string (preferred)
- Optional fallback: `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`

## PostgreSQL (Docker, recommended)

1. From repo root, run:

```bash
docker compose up --build
```

2. The database starts with:
    - DB: `reservoirai`
    - User: `reservoir`
    - Password: `reservoir`
    - Port: `5432`
3. The schema in `backend/postgres_schema.sql` is auto-applied on first DB
   startup via Docker init scripts.
4. On backend startup, idempotent vector schema convergence also runs for
   existing volumes (ensures pgvector extension, `chunks.embedding`, and
   `chunks_embedding_hnsw` index are present).
5. The backend service in Compose uses:
    - `DATABASE_URL=postgresql://reservoir:reservoir@db:5432/reservoirai`
    - Optional host repo mounts for `POST /ingest/repo-from-path`:
      `INGEST_REPO1_HOST_PATH` and `INGEST_REPO2_HOST_PATH` (both optional).
      If unset, Compose mounts a safe empty fallback directory.
6. The frontend service in Compose uses:
    - `NEXT_PUBLIC_BACKEND_API_URL=http://localhost:8000`
    - `NEXT_PUBLIC_BACKEND_DOCS_URL=http://localhost:8000`

If you need a clean re-init of schema data:

```bash
docker compose down -v
docker compose up --build
```

## Run the backend

### Docker Compose

From the repo root:

```bash
docker compose up --build
```

This starts all services:

- Backend API: [http://localhost:8000](http://localhost:8000)
- Frontend dashboard: [http://localhost:8501](http://localhost:8501)
- PostgreSQL: `localhost:5432`

### Local Python process

From the repo root (or if you're already in `backend`, skip the first line):

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

**Windows:** If `python` says "not found" or opens the Microsoft Store, try `py -m pip` and `py -m uvicorn`. If that fails, install Python from [python.org](https://www.python.org/downloads/) and check "Add python.exe to PATH", or disable the Store alias under Settings → Apps → App execution aliases.

Health check: `GET http://localhost:8000/health` → `{"status":"ok"}`.

## API docs (Swagger UI)

With the backend running, open:

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs) — interactive API docs; try endpoints from the browser.
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc) — alternative read-only API documentation.
- **OpenAPI JSON:** [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json) — raw OpenAPI 3 schema.

## Run the frontend (Next.js)

From the repo root (or if you're already in `frontend`, skip the first line):

```bash
cd frontend
npm install
npm run dev
```

Then open [http://localhost:8501](http://localhost:8501). The dashboard shows **Org Overview**, **Duplicate Explorer**, and **Capability View**; it talks to the backend at `NEXT_PUBLIC_BACKEND_API_URL`.

For the **API docs (Swagger)** link:

- In Docker Compose, use `NEXT_PUBLIC_BACKEND_DOCS_URL=http://localhost:8000` so your host browser can open docs.
- Do not use `http://backend:8000` for browser links; `backend` is only resolvable inside the Compose network.

## Troubleshooting

### Swagger link opens internal host and fails with `DNS_PROBE_FINISHED_NXDOMAIN`

Cause: `backend` is an internal Docker service hostname, not a host-browser DNS name.

Fix:

1. Ensure frontend env uses:
    - `NEXT_PUBLIC_BACKEND_API_URL=http://localhost:8000`
    - `NEXT_PUBLIC_BACKEND_DOCS_URL=http://localhost:8000`
2. Rebuild/restart frontend:

```bash
docker compose up -d --build frontend
```

3. Hard refresh the dashboard page and re-open the docs link.
