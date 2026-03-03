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
- `SUPABASE_URL` and `SUPABASE_KEY` — from your Supabase project

## Supabase (first-time setup)

1. **Create a project** in your Supabase org if you haven’t already (Dashboard → New project).
2. **Get URL and key:** In the project, go to **Settings → API**. Copy:
   - **Project URL** → use as `SUPABASE_URL` in `.env`
   - **Project API keys → anon public** → use as `SUPABASE_KEY` in `.env` (this is the client key the backend uses to talk to Postgres)
3. **Create tables:** Open **SQL Editor** in the dashboard, paste in the contents of `backend/supabase_schema.sql`, and run it. That creates `raw_files` and `chunks` (and indexes).
4. **Optional:** Under **Authentication → Policies**, you can leave default RLS or add policies so only your backend (using the anon key) can read/write these tables; for a single backend, the anon key with default policies is usually enough to get started.

## Run the backend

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

## Run the frontend (Python / Streamlit)

From the repo root (or if you're already in `frontend`, skip the first line):

```bash
cd frontend
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Then open [http://localhost:8501](http://localhost:8501). The dashboard shows **Org Overview**, **Duplicate clusters**, and **Capability View**; it talks to the backend at the URL set in the sidebar (default `http://localhost:8000`). Start the backend first so the frontend can connect.
