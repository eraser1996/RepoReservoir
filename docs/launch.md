# Launch and Pilot Run Guide

This guide is for Week 1-3 pilot execution, not feature development.
The objective is reliable ingestion and trustworthy duplicate insights.

## 1. Start services

From repo root:

```bash
docker compose up --build
```

Primary URLs:

- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Frontend dashboard (Next.js): `http://localhost:8501`

## 2. Verify health contract

Call:

```bash
curl http://localhost:8000/health
```

Expected shape:

- `status`: `ok` for pilot readiness
- `database_configured`: `true`
- `database_reachable`: `true`
- `webhook_secret_configured`: `true`
- `github_app_configured`: `true`

If `status` is `degraded`, do not run pilot ingestion until fixed.

## 3. Pilot scope freeze checklist (Phase 0)

Before running real PR events:

- Pick one pilot org.
- Pick pilot repos (target at least 3).
- Confirm file scope is code-only.
- Confirm exclusions:
    - `vendor/`
    - docs-only paths
    - generated artifacts
    - binary assets

Record this in your pilot notes before continuing.

## 4. Baseline run checklist

Use `POST /ingest/file` for deterministic baseline and at least 2 real merged PRs.
Track:

- failure count
- average ingest latency
- chunk count distribution
- top skip reasons

For repeatable collection and report output, use:

- `docs/pilot/README.md`
- `backend/scripts/pilot_baseline_runner.py`

## 5. Pilot execution sequence (Week 3)

1. Replay or trigger merged PR events for pilot repos.
2. Confirm webhook responses are `200` with no backend crashes.
3. Validate dashboard endpoints:
    - `GET /dashboard/org-overview`
    - `GET /dashboard/duplicate-clusters`
    - `GET /dashboard/capability-summary`
4. Run duplicate exploration and confirm at least one cluster by direct code review.
5. Produce pilot insight report and playback deck.

## 6. Operator recovery playbook (minimal)

When webhook ingestion fails for some files:

1. Check backend logs for `skip_reasons` and `failed_files` counters.
2. Fix configuration or permission issues first.
3. Reprocess by re-delivering the webhook event from GitHub, or replay using test payloads.
4. Confirm stable outputs across replay runs.

## 7. Embedding execution safety (pilot)

- Trigger embedding runs manually.
- Use explicit repo/path scope only.
- Keep query limits bounded (`top_k <= 50`).
- Avoid bulk full-org embedding jobs during pilot.
