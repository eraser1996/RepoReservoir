# How to launch ReservoirAI

Quick reference to run the backend and frontend locally.

**Prerequisites:** Python 3 installed and on PATH. On Windows, if `python` isn't found, use `py` instead.

---

## 0. All-in-one Docker (backend + frontend + db)

From the repo root:

```bash
docker compose up --build
```

Open:

- Frontend: http://localhost:8501
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs

---

## 1. Backend (API)

Open a terminal. From the repo root:

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

**Windows:** Use `py` instead of `python` if needed.

When you see **Uvicorn running on http://127.0.0.1:8000**, the backend is up.

| What                  | URL                          |
| --------------------- | ---------------------------- |
| Health check          | http://localhost:8000/health |
| Swagger UI (API docs) | http://localhost:8000/docs   |
| ReDoc                 | http://localhost:8000/redoc  |

Leave this terminal open.

---

## 2. Frontend (dashboard)

Open a **second** terminal. From the repo root:

```bash
cd frontend
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**Windows:** Use `py` instead of `python` if needed.

When Streamlit says **Local URL: http://localhost:8501**, open that in your browser. The dashboard uses the backend at `http://localhost:8000` by default (change it in the sidebar if your API runs elsewhere).

For the sidebar **API docs (Swagger)** link:

- Set **API docs URL** to a browser-reachable host URL (usually `http://localhost:8000`).
- If frontend runs in Docker, keep backend API URL as `http://backend:8000` for service calls, and keep docs URL as `http://localhost:8000` for browser navigation.

### Troubleshooting: `DNS_PROBE_FINISHED_NXDOMAIN` on `http://backend:8000/docs`

- `backend` works only inside Docker Compose networking.
- In browser links, use `http://localhost:8000/docs`.
- If needed, restart frontend after env changes:

```bash
docker compose up -d --build frontend
```

---

## Summary

| Service              | URL                   | Terminal |
| -------------------- | --------------------- | -------- |
| Backend (FastAPI)    | http://localhost:8000 | 1st      |
| Frontend (Streamlit) | http://localhost:8501 | 2nd      |

Start the backend first, then the frontend. For full setup (GitHub App, Supabase, `.env`), see [setup.md](setup.md).
