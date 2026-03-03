# How to launch ReservoirAI

Quick reference to run the backend and frontend locally.

**Prerequisites:** Python 3 installed and on PATH. On Windows, if `python` isn't found, use `py` instead.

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

| What | URL |
|------|-----|
| Health check | http://localhost:8000/health |
| Swagger UI (API docs) | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |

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

---

## Summary

| Service | URL | Terminal |
|---------|-----|----------|
| Backend (FastAPI) | http://localhost:8000 | 1st |
| Frontend (Streamlit) | http://localhost:8501 | 2nd |

Start the backend first, then the frontend. For full setup (GitHub App, Supabase, `.env`), see [setup.md](setup.md).
