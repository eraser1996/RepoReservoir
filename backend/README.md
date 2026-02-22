# ReservoirAI backend

Python FastAPI service: GitHub App webhook, fetch changed files on PR merge, store raw files and chunks in Supabase.

## Run

From this directory (`backend/`):

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Health: `GET http://localhost:8000/health`
- Webhook: `POST http://localhost:8000/webhook` (with GitHub signature)

See [../docs/setup.md](../docs/setup.md) for GitHub App and Supabase setup.
