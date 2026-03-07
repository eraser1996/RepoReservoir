# Pilot Baseline and Golden Dataset Runs

This folder provides repeatable input files for Phase 0 and Week 2 verification.

## Files

- `baseline-dataset.sample.json`: baseline corpus + webhook replay payloads.
- `golden-dataset.sample.json`: fixed golden dataset for stability comparisons.
- `golden-gate.sample.json`: threshold config for automatic golden run acceptance.
- `pilot-scope.sample.json`: explicit org/repo allowlist and excluded path prefixes.
- `insight-report.template.md`: pilot insight report template for Week 3 playback.
- `operator-notes.template.md`: run-time notes capture template for operator feedback.
- `post-week3-backlog.template.md`: ranked backlog template after pilot run.

## Pilot scope freeze configuration

Set `PILOT_SCOPE_CONFIG_PATH` to a JSON file matching
`pilot-scope.sample.json` to enforce pilot scope in webhook ingestion:

- `allowed_organizations`: org names allowed for merged PR ingestion.
- `allowed_repositories`: explicit `org/repo` entries allowed.
- `excluded_path_prefixes`: file path prefixes to skip at orchestration layer.

When allowlists are configured, webhook ingestion is skipped for repos that are
outside that scope.

## Run baseline instrumentation

From repo root (CLI):

```bash
python -m backend pilot --dataset docs/pilot/baseline-dataset.sample.json --api-base http://localhost:8000 --webhook-secret "$WEBHOOK_SECRET" --label baseline --output docs/pilot/baseline-report.sample.json
```

From `backend/` (script or CLI):

```bash
python scripts/pilot_baseline_runner.py \
  --dataset ../docs/pilot/baseline-dataset.sample.json \
  --api-base http://localhost:8000 \
  --webhook-secret "$WEBHOOK_SECRET" \
  --label baseline \
  --output ../docs/pilot/baseline-report.sample.json
```

Or `python cli.py pilot ...` with the same options (paths relative to `backend/`). See [backend/README.md](../backend/README.md) for full CLI options.

## Run golden dataset comparison

From repo root (CLI):

```bash
python -m backend pilot --dataset docs/pilot/golden-dataset.sample.json --api-base http://localhost:8000 --webhook-secret "$WEBHOOK_SECRET" --baseline-report docs/pilot/baseline-report.sample.json --gate-config docs/pilot/golden-gate.sample.json --fail-on-gate --label golden --output docs/pilot/golden-report.sample.json
```

From `backend/` (script or CLI):

```bash
python scripts/pilot_baseline_runner.py \
  --dataset ../docs/pilot/golden-dataset.sample.json \
  --api-base http://localhost:8000 \
  --webhook-secret "$WEBHOOK_SECRET" \
  --baseline-report ../docs/pilot/baseline-report.sample.json \
  --gate-config ../docs/pilot/golden-gate.sample.json \
  --fail-on-gate \
  --label golden \
  --output ../docs/pilot/golden-report.sample.json
```

The generated report includes:

- failure rate percent
- average/p50/p95/max latency
- ingest chunk count distribution
- duplicate cluster metrics (`cluster_count`, `top_cluster_occurrences`, `cross_repo_cluster_percent`)
- optional deltas vs baseline report
- optional gate result (`gate.passed` and per-check outcomes)

## Generate insight report

From repo root, generate the pilot insight report markdown from baseline and/or golden report JSON:

```bash
python -m backend report --baseline-report docs/pilot/baseline-report.local.json --golden-report docs/pilot/golden-report.local.json --output docs/pilot/insight-report.md
```

Provide at least one of `--baseline-report` or `--golden-report`. See [backend/README.md](../backend/README.md) for full options.
