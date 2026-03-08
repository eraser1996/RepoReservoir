## Plan: Multi-Provider Repository Ingestion

RepoReservoir should move to a provider-plugin architecture now, while scope is still manageable. The safest path is to first isolate current GitHub behavior behind interfaces (no behavior change), then add a normalized event/file ingestion contract and provider-aware schema fields, and only then onboard GitLab (followed by other providers).

**Steps**

1. Discovery baseline: catalog and freeze existing GitHub behavior as reference contracts in tests for webhook verification, merged-PR event detection, changed-file retrieval, and chunk ingestion flow. This prevents regressions during refactor.
2. Phase 1 - Abstraction seam (no feature change): introduce `backend/providers/` with shared interfaces and a provider factory; move current GitHub client/webhook logic into `providers/github/` while preserving existing behavior. _Blocks step 3._
3. Phase 1 - Runtime wiring: update app bootstrap and webhook handling to resolve provider implementation via config (`GIT_PROVIDER=github` default), but keep route shape and current operational behavior unchanged. _Depends on 2._
4. Phase 1 - Data model hardening: add `provider` and normalized `event_id` columns to `raw_files` (retain legacy `pr_number` for compatibility), then update write path to persist both for GitHub events. _Parallel with step 3 after migration scaffold exists._
5. Phase 1 - Test realignment: add/adjust unit and integration tests to validate provider dispatch, schema writes, and unchanged GitHub ingestion semantics. _Depends on 2, 3, 4._
6. Phase 2 - GitLab onboarding: implement `providers/gitlab` auth, webhook parsing/verification, and changed-file/content retrieval behind same interface; keep ingestion pipeline unchanged after normalization. _Depends on phase 1 complete._
7. Phase 2 - Provider normalization policy: enforce canonical repo identity and event metadata normalization (repo namespace, ref/commit, event id/type) before persistence and chunking. _Depends on 6._
8. Phase 3 - Additional providers: onboard Bitbucket/Gitea via same plugin seam, prioritizing whichever has strongest business demand. _Parallel by provider once contracts are stable._
9. Phase 3 - Operational hardening: provider-specific observability (metrics/log dimensions), configuration validation, and operator docs for setup, secrets, and webhook registration. _Depends on each provider implementation._

**Relevant files**

- `backend/app/main.py` — webhook entrypoint and provider dispatch integration point.
- `backend/app/config.py` — provider selection and credential/env validation.
- `backend/github/client.py` — source implementation to extract into provider plugin.
- `backend/github/webhook.py` — source webhook logic to normalize behind interface.
- `backend/store/raw_files.py` — persistence layer where provider/event metadata should be written.
- `backend/store/chunks.py` — ingestion transaction boundary to keep provider-independent.
- `backend/postgres_schema.sql` — schema currently carrying GitHub-centric fields.
- `backend/migrations/` — migration scripts for `provider` and `event_id` additions.
- `backend/tests/test_webhook.py` — webhook behavior contract tests.
- `backend/tests/test_webhook_handler.py` — ingestion path validation.
- `backend/tests/test_chunks.py` — chunk persistence invariants after normalization.
- `docs/pilot/README.md` and `docs/repo-upload-and-chunking.md` — architecture/operator documentation updates.

**Verification**

1. Run backend test suites for webhook, github client, ingestion/chunk persistence, and vector API flows; confirm zero GitHub regressions post-refactor.
2. Validate migration on fresh DB and existing pilot DB snapshot; confirm legacy rows remain queryable and new writes include `provider` + `event_id`.
3. Execute a provider-dispatch integration test matrix (`github` first, then `gitlab`) to verify signature handling, event normalization, and ingestion trigger rules.
4. Manually simulate webhook payloads for accepted and ignored events per provider to confirm routing and filtering behavior.
5. Confirm dashboards/analytics still function with mixed-provider records and no schema assumption breaks.

**Decisions**

- Include: backend ingestion abstraction, schema normalization, and first non-GitHub provider path.
- Exclude (initial rollout): frontend provider-management UI, full historical backfill across all prior raw records, and cross-provider dedup intelligence.
- Confirmed first additional provider: GitLab (highest conceptual divergence from GitHub, proving abstraction quality early).
- Confirmed rollout model: one active provider per deployment initially; defer multi-provider-per-instance until post-hardening.
- Backward compatibility policy: keep `pr_number` readable during transition; stop making it primary once `event_id` is adopted.

**Further Considerations**

1. Event scope recommendation: start with merged PR/MR ingestion parity only; defer push/branch indexing to a separate feature track.
2. Credential model recommendation: support one active provider per deployment first, then move to multi-provider-per-instance once operational complexity is understood.
3. Schema recommendation: treat `event_id` as text (not int) to avoid provider-specific constraints and future event-key composition issues.
