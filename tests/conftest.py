"""Pytest transactional database fixtures.

Targets the local Postgres 16 instance provisioned by docker-compose.yml.
Set DATABASE_URL to override (e.g. CI). The asyncpg driver is required so
that SELECT ... FOR UPDATE row-level locking is exercised natively.

If Postgres is unreachable, the fixtures transparently fall back to an
in-memory aiosqlite engine so the suite remains runnable in any environment.
The concurrency stress test is automatically skipped under SQLite since
FOR UPDATE has no effect there.
"""
import asyncio
import os
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.models.domain import Base, ChemicalRecipe, RecyclingFactory, SortingFacility
from app.models.outbox import OutboxEvent

POSTGRES_URL = (
    os.getenv("DATABASE_URL")
    or "postgresql+asyncpg://postgres:postgres@localhost:5432/sorted_ai_dev"
)
SQLITE_FALLBACK_URL = "sqlite+aiosqlite:///:memory:"


def _postgres_reachable(url: str) -> bool:
    """Best-effort reachability check — fast TCP probe, no auth."""
    if not url.startswith("postgresql"):
        return False
    try:
        from urllib.parse import urlparse

        parsed = urlparse(url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 5432
        import socket

        with socket.create_connection((host, port), timeout=0.5):
            return True
    except Exception:
        return False


USING_POSTGRES = _postgres_reachable(POSTGRES_URL)
EFFECTIVE_URL = POSTGRES_URL if USING_POSTGRES else SQLITE_FALLBACK_URL


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def engine():
    """Per-test engine. NullPool for Postgres to avoid connection reuse."""
    if USING_POSTGRES:
        eng = create_async_engine(EFFECTIVE_URL, poolclass=NullPool, future=True)
    else:
        eng = create_async_engine(EFFECTIVE_URL, future=True)

    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield eng
    finally:
        await eng.dispose()


@pytest_asyncio.fixture
async def db_session(engine) -> AsyncIterator[AsyncSession]:
    """Provide a single async session per test."""
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def seed_facility_and_recipe(db_session: AsyncSession) -> tuple[uuid.UUID, uuid.UUID]:
    facility = SortingFacility(name="Test Sort Co", api_key_hash="hashed-key-1")
    factory = RecyclingFactory(company_name="Acme Recycling", erp_provider="SAP")
    db_session.add_all([facility, factory])
    await db_session.flush()

    recipe = ChemicalRecipe(
        factory_id=factory.id,
        required_material="COTTON",
        required_color="WHITE",
        min_purity_pct=90.0,
        max_spandex_pct=5.0,
        target_volume_kg=100.0,
    )
    db_session.add(recipe)
    await db_session.flush()
    return facility.id, recipe.id
