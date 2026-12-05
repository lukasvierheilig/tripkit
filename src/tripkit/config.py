"""Configuration, read from environment variables with sensible local defaults."""

import os
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def database_url() -> str:
    """SQLAlchemy URL of the SQLite database (env: ``TRIPKIT_DB``, a file path)."""
    path = os.environ.get("TRIPKIT_DB")
    db_path = Path(path) if path else Path.home() / ".local" / "share" / "tripkit" / "tripkit.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{db_path}"


def server_host() -> str:
    """Host the backend binds to (env: ``TRIPKIT_HOST``)."""
    return os.environ.get("TRIPKIT_HOST", DEFAULT_HOST)


def server_port() -> int:
    """Port the backend listens on (env: ``TRIPKIT_PORT``)."""
    return int(os.environ.get("TRIPKIT_PORT", DEFAULT_PORT))


def api_url() -> str:
    """Base URL the CLI/TUI use to reach the backend (env: ``TRIPKIT_API_URL``)."""
    return os.environ.get("TRIPKIT_API_URL", f"http://{DEFAULT_HOST}:{DEFAULT_PORT}")
