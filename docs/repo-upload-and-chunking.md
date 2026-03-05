# Repo Ingestion and Deterministic Chunking

This document defines the pilot ingestion contract for Week 1-3.

## Ingestion model

Current ingestion path is webhook-first:

- GitHub `pull_request` webhook
- merged PR events only (`action=closed`, `pull_request.merged=true`)
- changed files fetched at `merge_commit_sha`
- each ingested file persisted as `raw_files` + `chunks` transactionally

There is also `POST /ingest/file` for controlled test runs and baseline replay.

## Supported file scope

Pilot scope is code-only.

Supported extensions:

- `.py`
- `.js`, `.mjs`, `.cjs`
- `.ts`, `.mts`, `.cts`
- `.go`
- `.java`
- `.cs`
- `.rs`
- `.rb`
- `.php`

## Deterministic skip rules

Files are skipped with explicit reasons. This prevents random behavior across runs.

Primary skip reasons:

- `removed`
- `excluded_path` (for paths like `vendor/`, `node_modules/`, `docs/`)
- `unsupported_extension`
- `binary_extension`
- `binary_content`
- `non_utf8_content`
- `fetch_failed_<status>`

## Chunking behavior

Chunking is deterministic and language-aware:

- Python AST parsing for top-level functions/classes
- Rule-based extraction for JS/TS, Go, Java, C#, Rust, Ruby, PHP
- Whole-file fallback when parsing fails or no valid units are found

Expected invariant:

- same file content + path -> same chunk boundaries and hash values

## Data integrity contract

For each individual file ingestion unit:

- `raw_files` insert and all corresponding `chunks` inserts happen in one transaction
- any error rolls back that file unit
- failure does not crash full PR processing

## Operator guidance

During pilot operations:

- monitor skip reason counters after each PR run
- replay representative merged PR payloads weekly
- confirm outputs are reproducible between runs
