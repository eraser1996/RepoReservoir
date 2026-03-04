"""Load configuration from environment."""
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()


def _get_private_key() -> str:
    """Return GitHub App private key (content or read from path)."""
    raw = os.getenv("GITHUB_APP_PRIVATE_KEY", "").strip()
    if not raw:
        return ""
    # If it looks like a path, read the file
    if "\n" not in raw and Path(raw).exists():
        return Path(raw).read_text()
    return raw


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in ("1", "true", "yes")


# GitHub App
GITHUB_APP_ID: str = os.getenv("GITHUB_APP_ID", "")
GITHUB_APP_PRIVATE_KEY: str = _get_private_key()
WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")


def _build_database_url_from_parts() -> str:
    """Build DATABASE_URL from discrete PG* env vars when available."""
    host = os.getenv("PGHOST", "").strip()
    port = os.getenv("PGPORT", "5432").strip()
    user = os.getenv("PGUSER", "").strip()
    password = os.getenv("PGPASSWORD", "").strip()
    database = os.getenv("PGDATABASE", "").strip()

    if not host or not user or not database:
        return ""

    user_quoted = quote_plus(user)
    password_part = f":{quote_plus(password)}" if password else ""
    return (
        f"postgresql://{user_quoted}{password_part}@{host}:{port}/{database}"
    )


# Embeddings (optional; used by POST /chunks/{id}/embed)
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()


# PostgreSQL
DATABASE_URL: str = (
    os.getenv("DATABASE_URL", "").strip() or _build_database_url_from_parts()
)


def has_database_config() -> bool:
    """Return True if the app has enough configuration to reach Postgres."""
    return bool(DATABASE_URL)


def has_openai_config() -> bool:
    """Return True if OpenAI API key is set (for embedding generation)."""
    return bool(OPENAI_API_KEY)
