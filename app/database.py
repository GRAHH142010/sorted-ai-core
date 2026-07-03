"""Async SQLAlchemy engine and session factory.

The engine URL is sourced from app.config.DATABASE_URL. A single
async_sessionmaker is exposed for use across the application.
"""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import DATABASE_URL, get_settings
from app.models.domain import Base

settings = get_settings()

# Async engine bound to the configured DATABASE_URL.
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    pool_pre_ping=True,
    future=True,
)

# Async session factory wrapper. autocommit is intentionally False so that
# transactions are explicit (commit() / rollback()).
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Initialize the database by creating all declared metadata tables.

    In production this should be replaced by Alembic migrations; this
    helper is provided for local dev, tests, and bootstrap.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def session_scope() -> AsyncIterator[AsyncSession]:
    """Context manager that yields a session and commits/rolls back on exit.

    Yields:
        AsyncSession bound to the configured engine.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
