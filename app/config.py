"""Small environment-based application settings."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def database_path() -> Path:
    """Return configured SQLite path, defaulting to a project-local database."""
    configured = os.getenv("PREWISE_DATABASE_PATH", str(PROJECT_ROOT / "data" / "prewise.sqlite3"))
    path = Path(configured)
    return path if path.is_absolute() else PROJECT_ROOT / path


def initialize_database_on_startup() -> bool:
    return os.getenv("PREWISE_INITIALIZE_DATABASE", "true").strip().lower() in {"1", "true", "yes"}
