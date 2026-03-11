## Plan: Next.js Tailwind Dashboard Migration

Replace the current Streamlit frontend with a Next.js (App Router) + Tailwind CSS v4 dashboard in a big-bang cutover, while keeping backend API scope at v1 parity and no-auth behavior. The implementation should deliver a hybrid UX: executive summary at top-level plus technical drill-down tables, and include a dedicated Admin UI for operator testing flows (upload/ingest/replay-style validation) using existing API endpoints.

**Steps**

1. Phase 0 - Migration baseline and UX contract: capture current Streamlit behavior as parity requirements (Org Overview, Duplicate Explorer, Capability View, backend health status, docs link), define v1 acceptance criteria, and map each Streamlit tab to Next.js route-level views. Add operator parity requirements for Admin testing actions in UI (single-file ingest, full-repo ingest, and path-based ingest). This is the scope guard for all later steps.
2. Phase 1 - Frontend platform bootstrap: scaffold a new Next.js app in `frontend/` with TypeScript, App Router, Tailwind CSS v4, ESLint, and a minimal folder architecture (`app`, `components`, `lib`, `types`). Add environment handling for `NEXT_PUBLIC_BACKEND_API_URL` and `NEXT_PUBLIC_BACKEND_DOCS_URL`. Depends on 1.
3. Phase 1 - Data layer and contracts: add typed API client wrappers and runtime-safe response mappers for `/health`, `/dashboard/org-overview`, `/dashboard/duplicate-clusters`, and `/dashboard/capability-summary`; also add typed request/response contracts for `/ingest/file`, `/ingest/repo`, and `/ingest/repo-from-path`. Include request timeout/error normalization and loading/empty/error state contracts. Parallel with 4 after 2 starts.
4. Phase 1 - Design system foundation: define Tailwind v4 theme tokens (color, spacing, radius, shadows, typography), global layout primitives (sidebar/top bar/content container), and reusable UI components (metric card, status badge, table shell, section header). Parallel with 3.
5. Phase 2 - Feature parity screens: implement the three dashboard experiences in Next.js with a hybrid layout: executive KPI row + drill-down data sections. Preserve current backend semantics and limits while improving usability with client-side sort/filter/search where possible without backend changes. Depends on 3 and 4.
6. Phase 2 - Admin UI implementation for operator testing: add a first-class `/admin` route that lets operators execute ingestion workflows from the browser (no CLI required), inspect result payloads, and quickly validate backend behavior during dev/test. Build as a controlled tools surface, not a generic CRUD panel. Depends on 3 and 4.
7. Phase 2 - Interaction and resilience hardening: add URL-driven navigation state, refresh controls, skeleton/loading states, retry affordances, in-form validation, and explicit backend connectivity diagnostics across both dashboard and admin routes. Keep no-auth model and avoid introducing backend scope changes in v1. Depends on 5 and 6.
8. Phase 3 - Container and runtime cutover: replace Streamlit Docker runtime with Node/Next.js runtime, update `docker-compose.yml` frontend env vars and exposed port mapping, and remove Python frontend assumptions from docs. Depends on 2, 5, and 6.
9. Phase 3 - Quality gates: add frontend unit/component tests and at least one end-to-end smoke path (health + dashboard views + admin ingest flows) in CI/local workflow. Depends on 7 and 8.
10. Phase 4 - Decommission and cleanup: remove obsolete Streamlit-specific files/dependencies and ensure repository docs, launch instructions, and runbooks reflect Next.js as the sole frontend, including Admin UI-based testing instructions. Depends on 9.

**Admin UI Section (New)**

Goal: provide a fast, repeatable in-UI path for testing ingestion and upload behavior without switching to scripts/terminal.

- **Route and IA**: Add `/admin` as a primary nav item beside Org Overview, Duplicate Explorer, and Capability View. Use task-focused panels (or tabs) for `Single File Ingest` (`POST /ingest/file`), `Repo Payload Ingest` (`POST /ingest/repo`), and `Path-Based Ingest` (`POST /ingest/repo-from-path`). Keep `/admin` clearly labeled as an operator/testing surface.
- **API mapping and payload ergonomics**: `Single File Ingest` captures `repo`, `path`, `content`, optional `commit_sha` (default `ingest`). `Repo Payload Ingest` supports both direct JSON editor mode and helper row-builder mode (`repo`, `commit_sha`, `files[]`). `Path-Based Ingest` captures `repo`, `path`, optional `commit_sha`. Client-side validation enforces required fields, `org/repo` shape, path normalization (`\\` to `/`), and pre-submit payload-size warning.
- **Response inspection and debugging**: Render ingest summaries (`ingested`, `failed`, success rate, first error), per-file result tables (`path`, `ok`, `raw_file_id`, `chunk_count`, `error`) for repo/path ingest, and direct `raw_file_id` + `chunk_ids` output for single-file ingest. Include collapsible raw request/response JSON and local-storage persistence of most recent successful payload per panel.
- **Guardrails and operator UX**: Show explicit warning copy that v1 is no-auth and intended for local/dev or controlled environments. Disable submit while in-flight and provide retry affordances. Normalize backend errors into actionable messages for `503` (`INGEST_REPO_BASE_PATH` missing), `403` (path outside base), `404` (path missing), and `400` (invalid payload/path). Keep a small `/health` diagnostics block visible.
- **Implementation constraints**: No new backend endpoints, no auth/RBAC in this phase, and no long-running job/websocket orchestration in v1.
- **Admin success criteria**: Browser flow can ingest one file and return chunk IDs, ingest multi-file JSON with per-file status, ingest by server path with clear guidance on misconfiguration/bounds errors, and copy request/response payloads for reproducible Swagger/curl reruns.

**Relevant files**

- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/app.py` - legacy Streamlit parity source to map behavior and remove during cleanup.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/requirements.txt` - remove Python frontend deps after cutover.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/Dockerfile` - replace Python/Streamlit image with Node/Next.js runtime build.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/app/admin/page.tsx` - new Admin UI route for operator ingestion/testing workflows.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/components/dashboard-shell.tsx` - add Admin nav entry and route affordance.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/components/admin/` - admin-specific form/result components for ingest operations.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/lib/api/ingest.ts` - typed client wrappers for ingest endpoints.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/frontend/types/ingest.ts` - request/response types used by admin panels.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/docker-compose.yml` - frontend service command/port/env updates for Next.js.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/backend/app/main.py` - API contract reference (no v1 behavior changes expected).
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/backend/tests/test_dashboard_api.py` - backend response contract reference for frontend typing.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/backend/tests/test_dashboard_seeded_integration.py` - seeded output reference for realistic UI data handling.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/docs/repo-upload-and-chunking.md` - ingest behavior contract and operator constraints for admin tooling.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/docs/setup.md` - replace Streamlit local/dev setup instructions with Next.js workflow.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/docs/launch.md` - update launch URLs and dashboard runtime assumptions.
- `c:/Users/Hayami/Code/AI Repo/RepoReservoir/README.md` - update frontend stack description and commands.

**Verification**

1. Run backend tests that define dashboard API contracts (`backend/tests/test_dashboard_api.py`, `backend/tests/test_dashboard_seeded_integration.py`) and confirm no backend regressions.
2. Run frontend static checks (typecheck + lint) and component tests for KPI cards, duplicate cluster table rendering, capability summary rendering, and admin ingest forms under loading/empty/error states.
3. Run end-to-end smoke tests against local docker-compose, validating:
4. dashboard routes: health indicator, org metrics, duplicate clusters, capability table, API docs link
5. admin routes: successful `/ingest/file`, successful `/ingest/repo`, and expected error handling for `/ingest/repo-from-path` when misconfigured
6. Validate responsive behavior manually on desktop and mobile widths for sidebar/nav, table overflow handling, form density, and result-table readability.
7. Confirm `docker compose up --build` yields working URLs with Next.js frontend and updated docs instructions, including Admin UI test workflow.

**Decisions**

- Confirmed scope: frontend parity first; no new backend endpoints in v1.
- Confirmed security model for v1: no authentication/authorization added in this refactor.
- Confirmed UX direction: hybrid dashboard (executive summary + technical drill-down).
- Added UX direction: dedicated Admin UI route for ingestion/testing workflows in browser.
- Confirmed rollout: big-bang replacement of Streamlit with Next.js.
- Included: Next.js + Tailwind v4 migration, reusable design system baseline, dashboard parity, admin ingest tooling, usability hardening, test coverage baseline.
- Excluded for v1: backend API expansion, auth/SSO, time-series analytics endpoints, long-running ingest job orchestration.

**Further Considerations**

1. Preferred table stack should be chosen before implementation starts: native table primitives (lighter) vs TanStack Table (more power, more setup).
2. Port strategy should be finalized during implementation kickoff: preserve host `8501` for continuity or move host frontend to `3000` for standard Next.js ergonomics.
3. Charting should be scoped explicitly: start with metric cards and data tables only, or include v1 trend charts with a lightweight charting library.
4. Admin route exposure strategy should be decided: always visible vs env-flagged visibility (`NEXT_PUBLIC_ENABLE_ADMIN_UI`) for safer non-dev deployments.
5. If admin usage grows, consider adding backend-side ingest run history endpoint in a future phase to avoid relying only on local browser state.
