"""Load configuration from environment."""
import os
from pathlib import Path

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

# Supabase
SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
