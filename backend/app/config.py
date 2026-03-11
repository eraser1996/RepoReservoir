"""Load configuration from environment."""
import json
import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PilotScopeConfig:
    """Operator-controlled pilot scope freeze configuration."""

    allowed_repositories: frozenset[str]
    allowed_organizations: frozenset[str]
    excluded_path_prefixes: tuple[str, ...]
    load_error: bool = False


def _normalize_repo_name(repo_full_name: str) -> str:
    """Normalize org/repo name to lower-case for deterministic matching."""
    return repo_full_name.strip().lower()


def _normalize_path_prefix(prefix: str) -> str:
    """Normalize path prefix value for prefix matching."""
    value = prefix.strip().lower().lstrip("/")
    if value and not value.endswith("/"):
        return f"{value}/"
    return value


def _normalize_path(path: str) -> str:
    """Normalize file path for deterministic scope checks."""
    return path.strip().lower().lstrip("/")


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


def env_int(name: str, default: int) -> int:
    """Return integer env value with safe fallback."""
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("Invalid integer env value", extra={"name": name})
        return default


def env_csv(name: str, default: str = "") -> list[str]:
    """Parse comma-separated env var into an ordered unique list."""
    raw = os.getenv(name, default)
    values = [item.strip() for item in raw.split(",") if item.strip()]
    return list(dict.fromkeys(values))


# GitHub App
GITHUB_APP_ID: str = os.getenv("GITHUB_APP_ID", "")
GITHUB_APP_PRIVATE_KEY: str = _get_private_key()
WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")
PILOT_SCOPE_CONFIG_PATH: str = os.getenv("PILOT_SCOPE_CONFIG_PATH", "").strip()

# Path-based repo ingest: allowed base directory on the server (empty = feature disabled)
INGEST_REPO_BASE_PATH: str = os.getenv("INGEST_REPO_BASE_PATH", "").strip()


@lru_cache(maxsize=1)
def get_pilot_scope_config() -> PilotScopeConfig | None:
    """Load optional pilot scope freeze JSON config from disk."""
    if not PILOT_SCOPE_CONFIG_PATH:
        return None

    config_path = Path(PILOT_SCOPE_CONFIG_PATH)
    if not config_path.exists():
        logger.warning("Pilot scope config file not found", extra={"path": str(config_path)})
        return PilotScopeConfig(
            allowed_repositories=frozenset(),
            allowed_organizations=frozenset(),
            excluded_path_prefixes=(),
            load_error=True,
        )

    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception as error:
        logger.exception("Failed to load pilot scope config: %s", error)
        return PilotScopeConfig(
            allowed_repositories=frozenset(),
            allowed_organizations=frozenset(),
            excluded_path_prefixes=(),
            load_error=True,
        )

    allowed_repositories = frozenset(
        _normalize_repo_name(value)
        for value in payload.get("allowed_repositories", [])
        if isinstance(value, str) and value.strip()
    )
    allowed_organizations = frozenset(
        value.strip().lower()
        for value in payload.get("allowed_organizations", [])
        if isinstance(value, str) and value.strip()
    )
    excluded_path_prefixes = tuple(
        prefix
        for prefix in (
            _normalize_path_prefix(value)
            for value in payload.get("excluded_path_prefixes", [])
            if isinstance(value, str) and value.strip()
        )
        if prefix
    )

    return PilotScopeConfig(
        allowed_repositories=allowed_repositories,
        allowed_organizations=allowed_organizations,
        excluded_path_prefixes=excluded_path_prefixes,
    )


def is_repo_in_pilot_scope(repo_full_name: str) -> tuple[bool, str | None]:
    """Return whether the repository is allowed by pilot scope freeze config."""
    scope = get_pilot_scope_config()
    if scope is None:
        return True, None
    if scope.load_error:
        return False, "scope_config_invalid"

    normalized_repo = _normalize_repo_name(repo_full_name)
    owner = normalized_repo.split("/", 1)[0]

    has_allowlist = bool(
        scope.allowed_repositories or scope.allowed_organizations
    )
    if not has_allowlist:
        return True, None

    if normalized_repo in scope.allowed_repositories:
        return True, None
    if owner in scope.allowed_organizations:
        return True, None

    return False, "repo_not_allowlisted"


def is_path_excluded_by_pilot_scope(path: str) -> bool:
    """Return True when path is excluded by pilot scope prefix rules."""
    scope = get_pilot_scope_config()
    if scope is None or scope.load_error:
        return False

    normalized = _normalize_path(path)
    for prefix in scope.excluded_path_prefixes:
        stripped = prefix.rstrip("/")
        if normalized == stripped or normalized.startswith(prefix):
            return True

    return False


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
EMBEDDING_SCOPE_ENFORCED: bool = env_bool("EMBEDDING_SCOPE_ENFORCED", True)
EMBEDDING_MAX_CONCURRENT: int = max(1, env_int("EMBEDDING_MAX_CONCURRENT", 2))
EMBEDDING_MIN_INTERVAL_MS: int = max(0, env_int("EMBEDDING_MIN_INTERVAL_MS", 0))
EMBEDDING_MAX_REQUESTS_PER_DAY: int = max(
    1,
    env_int("EMBEDDING_MAX_REQUESTS_PER_DAY", 500),
)
EMBEDDING_MAX_TEXT_CHARS: int = max(1, env_int("EMBEDDING_MAX_TEXT_CHARS", 8191))

# Logging
LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json").strip().lower()
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").strip().upper()

# API CORS
CORS_ALLOW_ORIGINS: list[str] = env_csv(
    "CORS_ALLOW_ORIGINS",
    (
        "http://localhost:3000,"
        "http://127.0.0.1:3000,"
        "http://localhost:8501,"
        "http://127.0.0.1:8501"
    ),
)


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
