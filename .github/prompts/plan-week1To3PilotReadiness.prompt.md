## Plan: Week 1-3 Pilot Readiness

Reframe Week 1-3 as a follow-up execution sprint (not a rebuild) to turn the current MVP into a reliable pilot for one real GitHub org. Prioritize end-to-end ingestion reliability, deterministic chunk quality, and actionable duplicate insights over adding new product surface area.

**Steps**

1. Phase 0 - Baseline and success contract (Day 1)  
   Define a written Week 3 success contract and lock metrics: one org connected, at least 3 repos indexed, at least 10 merged PRs processed, duplicate cluster report generated, and one pilot playback deck. _Blocks all later validation._
2. Phase 0 - Instrument baseline dataset (Day 1-2, parallel with step 3)  
   Run current stack against a representative test corpus using `POST /ingest/file` plus at least 2 real merged PR events to establish baseline failure rate, average ingest latency, and chunk volume distribution.
3. Phase 0 - Pilot repo selection and scope freeze (Day 1-2, parallel with step 2)  
   Pick the single pilot org/repo set, approved file-type scope (code-only), and explicit exclusions (`vendor/`, generated files, binary assets, docs-only paths).

4. Phase 1 - Ingestion reliability hardening (Week 1 core, depends on 1, 3)  
   Add robust webhook-path testing and failure handling: signature verification tests, merged-event gating tests, GitHub API failure-path tests, and persistence error-path coverage. Ensure failed file fetches are logged with reason and do not crash full PR processing.
5. Phase 1 - Binary and non-code file safeguards (Week 1 core, depends on 4)  
   Harden file filtering and binary detection in the GitHub client so unsupported/binary files are skipped deterministically with structured logs and counters.
6. Phase 1 - Data integrity guarantees (Week 1, depends on 4)  
   Enforce transactional ingestion semantics for raw file + chunk creation to avoid orphaned records and partial writes during webhook processing.
7. Phase 1 - Week 1 verification gate (end of Week 1, depends on 4-6)  
   Run a replay test of merged PR payloads; pass criteria: no unhandled exceptions, deterministic skip reasons, and reproducible ingestion outputs.

8. Phase 2 - Chunk quality and duplicate signal quality (Week 2 core, depends on 7)  
   Expand parser edge-case tests (syntax errors, unicode, large files, nested constructs) and validate that fallback behavior preserves deterministic chunking without silent loss.
9. Phase 2 - Analytics correctness and trustworthiness (Week 2 core, depends on 7)  
   Add store-level tests for org overview, duplicate cluster metrics, and capability summary calculations to make dashboard numbers auditable.
10. Phase 2 - Similarity query usability improvements (Week 2, depends on 8, 9)  
    Enhance vector query ergonomics for pilot use: SQL-level repo/path filtering and request guardrails (`limit` caps, sensible defaults) to avoid noisy results.
11. Phase 2 - Week 2 verification gate (end of Week 2, depends on 8-10)  
    Execute a fixed “golden dataset” run and compare duplicate metrics to baseline; pass criteria: stable metrics within expected delta and improved precision in top duplicate clusters.

12. Phase 3 - Pilot operations and storytelling readiness (Week 3 core, depends on 11)  
    Add lightweight ops essentials: structured logs, enriched `/health` checks (DB + critical config), and a minimal runbook for webhook troubleshooting and reprocessing.
13. Phase 3 - Controlled embedding workflow for pilot (Week 3, depends on 11)  
    Document and implement a safe embedding execution protocol (rate/concurrency limits, explicit selection scope, cost guardrails) so vector runs are predictable for a solo part-time operator.
14. Phase 3 - Pilot execution and feedback loop (Week 3, depends on 12, 13)  
    Run the selected pilot org through end-to-end flow, produce an insight report with concrete duplicate examples, capture operator notes, and convert issues into a ranked post-Week-3 backlog.
15. Phase 3 - Week 3 acceptance review (end of Week 3, depends on 14)  
    Hold a go/no-go against the Phase 0 success contract and decide next 4-week roadmap: production hardening vs feature expansion.

**Relevant files**

- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\PROJECT_GOAL.md` - update week narrative from “build components” to “pilot outcome milestones”.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\README.md` - align MVP scope and pilot success criteria with current capabilities.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\docs\launch.md` - add pilot-run sequence and operator checklist.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\docs\repo-upload-and-chunking.md` - formalize supported file scope and deterministic skip rules.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\app\main.py` - webhook handling, health contract, vector query guardrails.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\github\webhook.py` - merged PR orchestration, structured failure handling.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\github\client.py` - file fetch filtering, binary detection, skip reason logging.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\store\chunks.py` - transactional safety for chunk persistence.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\store\analytics.py` - metric correctness expectations and test targets.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\store\vectors.py` - similarity query filtering and pilot-friendly constraints.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\tests\test_parser.py` - parser robustness coverage expansion.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\tests\test_dashboard_api.py` - endpoint contract verification for dashboard outputs.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\tests\test_vector_api.py` - API-level vector behavior and guardrails.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\tests\test_vector_integration.py` - end-to-end DB + vector validation gate.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\tests\test_webhook.py` - new webhook reliability and signature test suite.
- `c:\Users\Hayami\Code\AI Repo\RepoReservoir\backend\tests\test_analytics.py` - new analytics correctness suite.

**Verification**

1. Test gate by phase:
    - End Week 1: webhook reliability suite + replay payload run.
    - End Week 2: parser/analytics/vector suite + golden dataset comparison.
    - End Week 3: pilot org end-to-end run with insight report.
2. API verification checklist:
    - `GET /health` returns healthy DB/config state.
    - `POST /webhook` handles merged and non-merged PR payloads correctly.
    - `GET /dashboard/org-overview` and duplicate endpoints match expected seeded metrics.
    - `POST /chunks/similar` returns filtered, bounded results with deterministic defaults.
3. Manual pilot acceptance:
    - At least one duplicate cluster validated by direct code inspection.
    - At least one capability summary item confirmed across multiple repos.
    - Operator runbook can recover from a failed webhook without code changes.

**Decisions**

- Include: reliability, chunk/metric correctness, pilot execution discipline, and minimal ops readiness.
- Exclude (for this 3-week window): PR comment bot, advanced multi-model orchestration, full enterprise deployment stack, large UI redesign.
- Assumption: solo part-time capacity means strict sequencing and only high-leverage improvements that directly increase pilot confidence.

**Further Considerations**

1. Pilot data strategy: Option A use one real org immediately; Option B dry-run on synthetic repos first; recommendation is A with one fallback synthetic dataset for repeatable tests.
2. Embedding spend policy: Option A strict manual trigger only; Option B limited scheduled batch; recommendation is A until pilot signal quality is confirmed.
3. Definition of “capability”: Option A keep current name-based proxy; Option B add lightweight tagging pass post-pilot; recommendation is A now, B in post-Week-3 roadmap.
