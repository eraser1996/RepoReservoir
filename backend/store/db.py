"""PostgreSQL connection helpers for store modules."""

from psycopg import Connection, connect

from app.config import DATABASE_URL, has_database_config


def get_connection() -> Connection:
    """Return a new PostgreSQL connection for write operations."""
    if not has_database_config():
        raise ValueError(
            "Database is not configured. Set DATABASE_URL or PG* vars."
        )
    return connect(DATABASE_URL)
