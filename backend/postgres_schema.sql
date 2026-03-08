-- PostgreSQL schema bootstrap for ReservoirAI.

create extension if not exists pgcrypto;
create extension if not exists vector;

-- Raw file content from PR merged events
create table if not exists raw_files (
  id uuid primary key default gen_random_uuid(),
  repo text not null,
  path text not null,
  commit_sha text not null,
  pr_number int not null,
  content text,
  created_at timestamptz not null default now()
);

create index if not exists raw_files_repo on raw_files (repo);
create index if not exists raw_files_commit_sha on raw_files (commit_sha);

-- Chunks (one per file in Week 1; function/class chunks in Week 2)
create table if not exists chunks (
  id uuid primary key default gen_random_uuid(),
  raw_file_id uuid references raw_files(id) on delete set null,
  repo text not null,
  path text not null,
  chunk_type text not null,
  name text,
  start_line int,
  end_line int,
  content text,
  content_hash text,
  embedding vector(1536),
  created_at timestamptz not null default now()
);

create index if not exists chunks_raw_file_id on chunks (raw_file_id);
create index if not exists chunks_repo on chunks (repo);
create index if not exists chunks_content_hash on chunks (content_hash);
-- HNSW index for cosine similarity search (created only when column exists)
create index if not exists chunks_embedding_hnsw on chunks using hnsw (embedding vector_cosine_ops) where embedding is not null;
