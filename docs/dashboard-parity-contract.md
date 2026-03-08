# Dashboard Parity Contract (Streamlit -> Next.js)

This document defines the v1 parity contract for the frontend migration from Streamlit to Next.js.

Scope target:

- Preserve existing dashboard behaviors from legacy Streamlit UI.
- Keep backend API scope unchanged for v1.
- Keep no-auth behavior for v1.
- Preserve host port continuity at `http://localhost:8501`.

## Locked v1 Decisions

- Table library: `@tanstack/react-table`
- Frontend host port: `8501`
- Charting: excluded in v1 (KPI cards + tables only)

## Route and Behavior Mapping

### 1) Org Overview

Legacy source:

- `frontend/app.py` (removed during migration)

Next.js route:

- `frontend/app/page.tsx`

Parity requirements:

- Displays org summary metrics from `GET /dashboard/org-overview`.
- KPI set is present:
    - Repos Indexed
    - Chunks Analyzed
    - Duplication
    - Files Analyzed
    - Functions Detected
- Shows loading state while request is in flight.
- Shows actionable error state with retry when request fails.
- Supports manual refresh action.

### 2) Duplicate Explorer

Legacy source:

- `frontend/app.py` (removed during migration)

Next.js route:

- `frontend/app/duplicate-clusters/page.tsx`

Parity requirements:

- Loads from `GET /dashboard/duplicate-clusters?limit=50`.
- Renders cluster-level table with hash and aggregate counts.
- Renders location-level table with repo/path/chunk metadata.
- Supports client-side sorting and search.
- Shows loading state while request is in flight.
- Shows actionable error state with retry when request fails.
- Caps rendered location rows for browser safety and warns when truncated.

### 3) Capability View

Legacy source:

- `frontend/app.py` (removed during migration)

Next.js route:

- `frontend/app/capability-view/page.tsx`

Parity requirements:

- Loads from `GET /dashboard/capability-summary?limit=100`.
- Renders capability rows with chunk type, usage count, repo count, and repo list.
- Supports client-side sorting and search.
- Shows loading state while request is in flight.
- Shows actionable error state with retry when request fails.

### 4) Global Health and Docs Link

Legacy source:

- `frontend/app.py` sidebar status and docs link

Next.js implementation:

- `frontend/components/dashboard-frame.tsx`
- `frontend/components/dashboard-shell.tsx`
- `frontend/lib/api/dashboard.ts`
- `frontend/lib/env.ts`

Parity requirements:

- Calls `GET /health` and surfaces backend online/offline status.
- Displays DB and webhook configuration health indicators.
- Exposes API docs link to `${NEXT_PUBLIC_BACKEND_DOCS_URL}/docs`.
- Works with default host-reachable backend URL (`http://localhost:8000`).

## API Contract Guardrails

Required endpoints and shapes are unchanged for v1:

- `GET /health`
- `GET /dashboard/org-overview`
- `GET /dashboard/duplicate-clusters`
- `GET /dashboard/capability-summary`

Backend contract references:

- `backend/app/main.py`
- `backend/tests/test_dashboard_api.py`
- `backend/tests/test_dashboard_seeded_integration.py`

Frontend typed client references:

- `frontend/lib/api/dashboard.ts`
- `frontend/lib/mappers.ts`
- `frontend/types/dashboard.ts`

## Runtime and Cutover Contract

Cutover requirements:

- Streamlit runtime removed.
- Next.js runtime is sole frontend runtime.
- Frontend Docker image is Node/Next.js standalone.
- Compose frontend env uses:
    - `NEXT_PUBLIC_BACKEND_API_URL`
    - `NEXT_PUBLIC_BACKEND_DOCS_URL`
- Frontend host port remains `8501`.

References:

- `frontend/Dockerfile`
- `docker-compose.yml`
- `README.md`
- `docs/setup.md`
- `docs/launch.md`

## Verification Matrix

### Local and CI checks

Frontend static and unit checks:

- `npm run lint`
- `npm run typecheck`
- `npm run test`
- `npm run build`

E2E smoke:

- `npm run test:e2e`
- File: `frontend/tests/e2e/dashboard-smoke.spec.ts`

Backend contract checks:

- `backend/tests/test_dashboard_api.py`
- `backend/tests/test_dashboard_seeded_integration.py`

CI workflow:

- `.github/workflows/frontend-dashboard.yml`

### Manual acceptance checklist

- Open `http://localhost:8501` and verify all three views are reachable.
- Verify health badge reflects backend availability.
- Verify docs link opens backend Swagger page.
- Verify duplicate and capability tables support search/sort.
- Verify desktop and mobile layouts are usable (navigation, table overflow, KPI readability).

## Non-goals (v1)

- No auth/SSO changes.
- No backend endpoint expansion for dashboard v1.
- No charting/time-series views in this migration.
- No admin controls.
