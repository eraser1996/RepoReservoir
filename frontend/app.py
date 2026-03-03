"""ReservoirAI — Python frontend (Streamlit)."""
# pyright: reportMissingImports=false, reportMissingModuleSource=false

import os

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
    value=os.getenv("BACKEND_API_URL", "http://localhost:8000"),
    help="Base URL of the FastAPI backend.",
)

docs_url = st.sidebar.text_input(
    "API docs URL",
    value=os.getenv("BACKEND_DOCS_URL", api_url),
    help="Browser-accessible base URL for API docs link.",
)


# --- Helpers ---
def check_backend(base: str) -> bool:
    """Check whether the backend health endpoint is reachable."""
    try:
        r = requests.get(f"{base.rstrip('/')}/health", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def fetch_json(base: str, endpoint: str, params: dict | None = None) -> dict:
    """Fetch JSON from backend and raise readable error for Streamlit UI."""
    response = requests.get(
        f"{base.rstrip('/')}{endpoint}",
        params=params,
        timeout=8,
    )
    response.raise_for_status()
    return response.json()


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
        try:
            overview = fetch_json(api_url, "/dashboard/org-overview")
            col1, col2, col3 = st.columns(3)
            col1.metric("Repos indexed", overview.get("repos_indexed", 0))
            col2.metric("Chunks analyzed", overview.get("chunks_analyzed", 0))
            duplication = float(overview.get("duplication_percent", 0.0))
            col3.metric("Duplication", f"{duplication:.2f}%")
        except requests.RequestException as err:
            st.error(f"Failed to load org overview: {err}")
    else:
        st.warning("Connect the backend to see org stats.")

with tab2:
    st.subheader("Duplicate Explorer")
    if backend_ok:
        try:
            payload = fetch_json(
                api_url,
                "/dashboard/duplicate-clusters",
                params={"limit": 50},
            )
            clusters = payload.get("clusters", [])
            if not clusters:
                st.info("No duplicate clusters found yet.")
            else:
                summary_rows: list[dict] = []
                location_rows: list[dict] = []
                for cluster in clusters:
                    summary_rows.append(
                        {
                            "content_hash": cluster.get("content_hash"),
                            "occurrences": cluster.get("occurrences", 0),
                            "repo_count": cluster.get("repo_count", 0),
                            "min_len": cluster.get("min_content_length", 0),
                            "max_len": cluster.get("max_content_length", 0),
                        }
                    )
                    for location in cluster.get("locations", []):
                        location_rows.append(
                            {
                                "content_hash": cluster.get("content_hash"),
                                "repo": location.get("repo"),
                                "path": location.get("path"),
                                "chunk_type": location.get("chunk_type"),
                                "name": location.get("name"),
                                "start_line": location.get("start_line"),
                                "end_line": location.get("end_line"),
                            }
                        )

                st.markdown("**Clusters**")
                st.dataframe(summary_rows, use_container_width=True)
                st.markdown("**Locations**")
                st.dataframe(location_rows, use_container_width=True)
        except requests.RequestException as err:
            st.error(f"Failed to load duplicate clusters: {err}")
    else:
        st.warning("Connect the backend to see duplicate clusters.")

with tab3:
    st.subheader("Capability View")
    if backend_ok:
        try:
            payload = fetch_json(
                api_url,
                "/dashboard/capability-summary",
                params={"limit": 100},
            )
            capabilities = payload.get("capabilities", [])
            if not capabilities:
                st.info("No capabilities found yet.")
            else:
                capability_rows = []
                for item in capabilities:
                    capability_rows.append(
                        {
                            "capability": item.get("capability"),
                            "chunk_type": item.get("chunk_type"),
                            "usage_count": item.get("usage_count"),
                            "repo_count": item.get("repo_count"),
                            "repos": ", ".join(item.get("repos", [])),
                        }
                    )
                st.dataframe(capability_rows, use_container_width=True)
        except requests.RequestException as err:
            st.error(f"Failed to load capability summary: {err}")
    else:
        st.warning("Connect the backend to see capabilities.")

st.sidebar.divider()
st.sidebar.markdown("[API docs (Swagger)](%s/docs)" % docs_url.rstrip("/"))
