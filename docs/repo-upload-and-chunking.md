# Repo Upload and Chunking Design

How we handle "uploading" repos and how we break them up for duplicate/capability detection — and whether an agent should participate.

---

## Current State

- **Ingestion:** Only via **GitHub webhook** on **PR merge**. We fetch the list of changed files for that PR, get file contents at `merge_commit_sha`, then store each as `raw_files` and run chunking.
- **Chunking:** Fully **deterministic**, no AI. **Python** has AST-based function/class chunking; **all other languages** currently fall back to one chunk per file. Target is to add parsers for major types (JS/TS, Go, Java, C#, Rust, Ruby, PHP) so each is broken into functions/classes (or equivalent); see §2.
- There is **no** "index a whole repo" or "upload this repo" flow today; we only see files that changed in a merged PR.

---

## 1. How should we handle "uploading" repos?

Two complementary flows make sense:

### A. Keep webhook flow (already there)

- **When:** Every time a PR is merged in an installed repo.
- **What:** Changed files only → raw_files + chunks.
- **Pros:** No extra UI, always up to date for active repos.
- **Cons:** Repos that never merge PRs (or we weren’t installed yet) never get indexed; no "full repo" view.

### B. Add an "index repo" flow (recommended)

- **When:** User (or admin) triggers "index this repo" — e.g. from dashboard or API.
- **How:**
  - Call GitHub API to **list tree** for a ref (e.g. `main`, or default branch): `GET /repos/{owner}/{repo}/git/trees/{sha}?recursive=1`.
  - Filter to **code paths** you care about (e.g. `*.py`, `src/**`, exclude `vendor/`, `node_modules/`, `.git`).
  - For each file path, fetch content (same way as PR flow), then run existing pipeline: `save_raw_file` → `save_chunks_for_file`.
- **Commit / ref:** Store which ref was indexed (e.g. `main` at `abc123`) so you can re-index later or show "last indexed at …".
- **Scope:** Optionally allow "index whole repo" vs "index only these paths" so teams can limit to `src/` or one app.

So: **upload = "trigger an index of repo (and optionally paths) at a given ref."** No literal file upload; we pull from GitHub using the App’s access.

---

## 2. How do we determine how to break it up?

We use a **rule-based, language-aware strategy** so that all major code types are chunked in a useful way (functions, classes, etc.), not just Python.

### Supported language types (target)

| Language      | Extensions     | Chunk units (goal) |
|---------------|----------------|--------------------|
| **Python**    | `.py`          | Top-level functions, classes (implemented) |
| **JavaScript**| `.js`, `.mjs`, `.cjs` | Top-level functions, classes; fallback: file (implemented) |
| **TypeScript**| `.ts`, `.mts`, `.cts` | Same as JS (implemented) |
| **Go**        | `.go`          | Functions, methods (by `func`); fallback: file (implemented) |
| **Java**      | `.java`        | Top-level classes, interfaces, enums; fallback: file (implemented) |
| **C#**        | `.cs`          | Classes, structs, interfaces; fallback: file (implemented) |
| **Rust**      | `.rs`          | `fn`, `impl` blocks, `mod`; fallback: file (implemented) |
| **Ruby**      | `.rb`          | `def`, `class`, `module`; fallback: file (implemented) |
| **PHP**       | `.php`         | Functions, classes; fallback: file (implemented) |
| **Other**     | (any)          | One chunk per file |

For each supported type we aim for: **one chunk per function/class (or equivalent)**, with a **whole-file fallback** on parse error or when there are no such units. Same idea as Python: deterministic, no AI, good for duplicate detection.

### Current state vs target

- **Implemented:** **Python** (AST), **JavaScript/TypeScript** (regex + braces), **Go**, **Java**, **C#**, **Rust**, **Ruby**, **PHP** (regex + braces / Ruby `end`). Each yields function/class (or equivalent) chunks with whole-file fallback on parse error.
- **Unsupported extensions:** One chunk per file.

### Recommendation

- **Implement chunking for the major types above**, not just Python. Keeps duplicate detection meaningful across typical org stacks.
- **Keep it deterministic and fast:** same file → same chunks; no API calls in the break-up step.
- **Make chunking pluggable:** one entry point (e.g. by extension or MIME) that dispatches to the right parser; add new languages without changing the upload/index pipeline.
- **Optional later:** Semantic or agent-assisted chunking (e.g. splitting huge functions) as a second pass or opt-in strategy.

So: **break-up is determined by the chunking strategy per language (parser- or rule-based).** Upload/index only decides *which files* to run through that strategy.

---

## 3. Should an Agent participate?

**Short answer:** **Not in the "break it up" step for MVP.** Use an agent only **after** chunks exist (Week 6: tags, summaries, duplicate linking).

### Chunking (break-up) step

- **Recommendation: no agent here.**
  - Chunking stays **deterministic and cheap**: same repo → same chunks every time; no API calls per file.
  - Duplicate detection (Week 5) and capability tagging (Week 6) depend on stable, comparable units; function/class boundaries are a good default.
- **Optional later:** An "agent-assisted" chunking mode could:
  - Propose **semantic boundaries** (e.g. "this 200-line function should be two chunks") or merge tiny chunks.
  - Be a **second pass** or an optional strategy, not the default, so cost and complexity stay under control.

### After chunks exist (Week 6 and beyond)

- **Agent should participate here:** generate 5-word capability tag, short summary, attach to chunk, link duplicates. That’s the right place for AI: interpreting *what* a chunk does, not *where* to cut the file.

So: **upload → deterministic chunking (current rules) → store chunks → later: agent adds tags/summaries/duplicate links.** Optionally add "index repo" so you can upload/index whole repos (or paths) at a ref; break-up is still rule-based unless you add an optional agent-assisted strategy later.

---

## 4. What you need to start testing

### Test the current pipeline (webhook + Python chunking + vectors)

1. **Run the stack:** `docker compose up --build` (see [setup.md](setup.md)). Backend, frontend, Postgres (with pgvector) and schema are ready.
2. **Env:** `.env` with `DATABASE_URL` (or use Compose defaults). For embeddings: `OPENAI_API_KEY`. For webhook: `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY`, `WEBHOOK_SECRET`.
3. **Existing DB:** Startup now auto-converges vector schema for existing DB volumes.
  If you need manual recovery, run:
   ```bash
   docker exec -i reservoir-db psql -U reservoir -d reservoirai < backend/migrations/001_add_chunks_embedding.sql
   ```
4. **Webhook path:** Install the GitHub App on a test repo, point webhook to your URL (e.g. ngrok), then **merge a PR**. That ingests changed files and runs chunking (Python → function/class; others → one chunk per file). You can then use the dashboard, duplicate clusters, and either `POST /chunks/{id}/embedding` (manual/provider-agnostic) or `POST /chunks/{id}/embed` (OpenAI), then `POST /chunks/similar`.

### Test without GitHub (no webhook / no PR merge)

Use the **ingest endpoint** so you can push files and see chunking/embeddings without setting up the App or merging PRs:

- **`POST /ingest/file`** — Body: `repo`, `path`, `content`, optional `commit_sha`. Runs the same pipeline as the webhook: `save_raw_file` → `save_chunks_for_file`. Returns raw file id and chunk ids. Use this to:
  - Test **Python chunking** (send a `.py` file with several functions/classes; check that you get multiple chunks).
  - Test **other extensions** (they become one chunk per file until we add parsers).
  - Then call `POST /chunks/{chunk_id}/embedding` (or `/embed` if using OpenAI) and `POST /chunks/similar` to test the vector flow.

### Test "index repo" (full repo at a ref)

Not implemented yet. To test it we need to add an **"index repo"** flow that uses the GitHub API tree + file fetch and runs the same ingest pipeline for each file. See §1B.

### Test multi-language chunking

Only **Python** is chunked at function/class level today. To test JS/TS, Go, Java, etc., we need to add the corresponding parsers (see §2); until then, non-Python files will appear as one chunk per file. You can still ingest them via the webhook or `POST /ingest/file` and confirm they’re stored and embeddable.
