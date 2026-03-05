# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project aims to follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned

- Add capability labeling/summarization pipeline.
- Add PR comment automation for duplicate detection hints.

### Added (Week 3 — Vector setup)

- Embedding column `vector(1536)` and HNSW index on `chunks`; migration for existing DBs.
- Vector store: `update_chunk_embedding`, `find_similar_chunks`, `get_chunk_embedding` in `store.vectors`.
- API: `POST /chunks/similar` (by embedding or chunk_id), `POST /chunks/{chunk_id}/embed` (OpenAI).
- Config: `OPENAI_API_KEY`; optional for embedding generation.
- Tests for vector store and vector API endpoints.
- Provider-agnostic endpoint `POST /chunks/{chunk_id}/embedding` for storing precomputed vectors.
- Integration test `backend/tests/test_vector_integration.py` to verify pgvector-backed similarity end-to-end.

### Changed

- Backend startup now auto-runs idempotent vector schema convergence for existing DB volumes.

## [0.2.0] - 2026-03-02

### Added

- Dashboard API endpoints for org overview, duplicate clusters, and capability summary.
- Streamlit dashboard tabs for org metrics, duplicate explorer, and capability view.
- PostgreSQL schema bootstrap with `raw_files` and `chunks` tables plus indexes.
- Test coverage for parser behavior, chunk persistence, and dashboard endpoint contracts.
- Containerized local development workflow via Docker Compose.

### Changed

- Migrated storage from Supabase-oriented setup to PostgreSQL-backed persistence.
- Refactored backend ingestion and analytics flow to query PostgreSQL directly.
- Updated setup and launch documentation for backend, frontend, and Docker workflows.

### Notes

- Main milestone commits: `6212d7a`, `9881def`, `25592b5`.

## [0.1.0] - 2026-02-22

### Added

- Initial backend project structure.
- Initial project documentation and goals.

### Notes

- Bootstrap commit: `0888670`.

[Unreleased]: https://github.com/eraser1996/RepoReservoir/compare/25592b5...HEAD
[0.2.0]: https://github.com/eraser1996/RepoReservoir/compare/0888670...25592b5
[0.1.0]: https://github.com/eraser1996/RepoReservoir/commit/0888670
