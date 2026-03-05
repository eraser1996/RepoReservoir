# ReservoirAI Pilot Goal (Week 1-3 Follow-Up Sprint)

ReservoirAI is already an MVP. This 3-week sprint is not a rebuild.
The goal is to make the current product reliable enough for one real pilot org.

## Success Contract (locked on Day 1)

By end of Week 3, all of the following must be true:

- One GitHub org is connected and scoped.
- At least 3 repositories are indexed.
- At least 10 merged PRs are processed end-to-end.
- One duplicate cluster report is generated and validated by code inspection.
- One pilot playback deck is produced with findings and next actions.

## Scope for This Sprint

Included:

- Ingestion reliability and deterministic skip behavior.
- Chunking quality hardening and parser fallback coverage.
- Analytics correctness for dashboard trust.
- Similarity query guardrails for pilot operators.
- Minimal operations readiness (health checks, structured logs, runbook).

Explicitly excluded for this window:

- PR comment bot.
- Advanced multi-model orchestration.
- Enterprise deployment platform work.
- Large dashboard redesign.

## Phase Plan

### Phase 0 (Day 1-2): Baseline and scope freeze

- Freeze pilot org/repo scope.
- Freeze file scope: code only.
- Freeze exclusions: `vendor/`, generated files, binary assets, docs-only paths.
- Establish baseline metrics from test corpus + real merged PR events:
    - ingestion failure rate
    - average ingestion latency
    - chunk volume distribution

### Phase 1 (Week 1): Reliability hardening

- Webhook reliability:
    - signature verification tests
    - merged-event gating tests
    - GitHub API failure path tests
    - persistence failure-path tests
- File safeguards:
    - deterministic binary/non-code skip handling
    - structured skip reason logging and counters
- Data integrity:
    - per-file transactional ingestion semantics

Week 1 gate:

- Replay merged PR payloads with no unhandled exceptions.
- Skip reasons are deterministic and reproducible.
- Replays produce stable ingestion outputs.

### Phase 2 (Week 2): Chunk and signal quality

- Parser robustness coverage:
    - syntax errors
    - unicode
    - large files
    - nested constructs
- Analytics correctness tests for:
    - org overview
    - duplicate clusters
    - capability summary
- Similarity query usability:
    - repo/path filtering
    - bounded result limits with sensible defaults

Week 2 gate:

- Run a fixed golden dataset.
- Duplicate metrics remain stable within expected delta.
- Top duplicate clusters have improved precision.

### Phase 3 (Week 3): Pilot operations and narrative

- Ops essentials:
    - structured logs
    - enriched `/health` (DB + critical config)
    - webhook troubleshooting + reprocessing runbook
- Controlled embedding workflow:
    - explicit run scope
    - bounded concurrency/rate
    - spend guardrails
- Pilot execution:
    - run scoped org end-to-end
    - produce insight report
    - capture operator notes
    - rank post-pilot backlog

Week 3 gate:

- Go/no-go review against the success contract.
- Decide next 4-week plan:
    - production hardening, or
    - selective feature expansion.

## Operating Assumptions

- Solo, part-time execution requires strict sequencing.
- High-leverage reliability work is prioritized over new surface area.
- Real pilot signal matters more than feature breadth.
