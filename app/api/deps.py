"""FastAPI dependency providers.

The `get_db_session` dependency yields a request-scoped AsyncSession
inside a try/finally block, ensuring transactions are committed on
successful returns and rolled back on raised exceptions. The session
is always closed.
"""
from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped async database session.

    Wraps the session lifecycle in try/except/finally to guarantee:
      * commit on success
      * rollback on raised exception
      * close in all cases
    """
    session: AsyncSession = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


__all__ = ["get_db_session", "Depends"]
