"""ReservoirAI — Python frontend (Streamlit)."""
import streamlit as st
import requests

st.set_page_config(
    page_title="ReservoirAI",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Config (sidebar) ---
st.sidebar.title("ReservoirAI")
st.sidebar.caption("Organizational memory for AI-native engineering")

api_url = st.sidebar.text_input(
    "Backend API URL",
    value="http://localhost:8000",
    help="Base URL of the FastAPI backend.",
)

# --- Helpers ---
def check_backend(base: str) -> bool:
    try:
        r = requests.get(f"{base.rstrip('/')}/health", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


# --- Main ---
backend_ok = check_backend(api_url)
if backend_ok:
    st.sidebar.success("Backend connected")
else:
    st.sidebar.error("Backend unreachable. Start it with: uvicorn app.main:app --reload")

st.title("📦 ReservoirAI Dashboard")
st.caption("Cross-repo duplicate and capability detection for GitHub orgs")

# Tabs: Org Overview | Duplicate clusters | Capability View
tab1, tab2, tab3 = st.tabs(["Org Overview", "Duplicate clusters", "Capability View"])

with tab1:
    st.subheader("Org Overview")
    if backend_ok:
        st.info("Repos indexed, chunks analyzed, and % duplication will appear here once the backend exposes these APIs.")
    else:
        st.warning("Connect the backend to see org stats.")
    st.metric("Repos indexed", "—")
    st.metric("Chunks analyzed", "—")
    st.metric("Duplication", "—")

with tab2:
    st.subheader("Duplicate Explorer")
    if backend_ok:
        st.info("Similar chunks, similarity %, and repo location will appear here when duplicate-detection APIs are available.")
    else:
        st.warning("Connect the backend to see duplicate clusters.")
    st.dataframe([], use_container_width=True)

with tab3:
    st.subheader("Capability View")
    if backend_ok:
        st.info("List of capability tags and where they are used will appear here when the backend supports it.")
    else:
        st.warning("Connect the backend to see capabilities.")
    st.dataframe([], use_container_width=True)

st.sidebar.divider()
st.sidebar.markdown("[API docs (Swagger)](%s/docs)" % api_url.rstrip("/"))
