-- Add embedding column and HNSW index for existing DBs (e.g. created before schema included vector).
-- Safe to run multiple times (IF NOT EXISTS / IF NOT EXISTS).
-- For new installs, postgres_schema.sql already defines the column and index.

alter table chunks add column if not exists embedding vector(1536);

create index if not exists chunks_embedding_hnsw
  on chunks using hnsw (embedding vector_cosine_ops)
  where embedding is not null;
