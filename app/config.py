"""Pydantic Settings env validator.

Exposes module-level constants consumed across the application, including
the SQLAlchemy async database URL.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Static fields — values can still be overridden via environment variables.
    PROJECT_NAME: str = "SORTED AI Core"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"

    # Operational flags.
    DEBUG: bool = False
    DATABASE_ECHO: bool = False


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


# Module-level settings singleton — convenient for `from app.config import settings`.
settings: Settings = get_settings()

# Module-level dynamic defaults — exposed as plain constants for import-time
# use (e.g. `from app.config import DATABASE_URL`).
PROJECT_NAME: str = settings.PROJECT_NAME
API_V1_STR: str = settings.API_V1_STR
DATABASE_URL: str = settings.DATABASE_URL
