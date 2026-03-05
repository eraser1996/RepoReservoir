"""PostgreSQL connection helpers for store modules."""

from psycopg import Connection, connect, sql

from app.config import DATABASE_URL, has_database_config


def get_connection() -> Connection:
    """Return a new PostgreSQL connection for write operations."""
    if not has_database_config():
        raise ValueError(
            "Database is not configured. Set DATABASE_URL or PG* vars."
        )
    return connect(DATABASE_URL)


def ensure_vector_schema() -> None:
    """Ensure pgvector extension, embedding column, and vector index exist."""
    ddl_statements = [
        sql.SQL("create extension if not exists vector"),
        sql.SQL(
            "alter table chunks add column if not exists embedding vector(1536)"
        ),
        sql.SQL(
            "create index if not exists chunks_embedding_hnsw "
            "on chunks using hnsw (embedding vector_cosine_ops) "
            "where embedding is not null"
        ),
    ]

    with get_connection() as conn:
        with conn.cursor() as cur:
            for statement in ddl_statements:
                cur.execute(statement)
        conn.commit()
