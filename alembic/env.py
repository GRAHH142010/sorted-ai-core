from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import pool
from app.config import settings  # Ensure your app settings are imported at the top

async def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    
    # Grab the URL directly from application configuration
    database_url = settings.DATABASE_URL

    # Configure engine with optimized connection pooling for better performance
    if "sqlite" in database_url:
        # SQLite doesn't benefit from connection pooling (file-based database)
        connectable = create_async_engine(
            database_url,
            poolclass=pool.NullPool,
            echo=False,  # Disable SQL logging for better performance
        )
    else:
        # Production databases benefit from optimized connection pooling
        connectable = create_async_engine(
            database_url,
            poolclass=pool.QueuePool,
            pool_size=10,  # Keep 10 connections open by default
            max_overflow=20,  # Allow up to 20 additional connections during peak load
            pool_timeout=30,  # Wait up to 30 seconds for a connection from pool
            pool_recycle=3600,  # Recycle connections after 1 hour to prevent stale connections
            pool_pre_ping=True,  # Verify connections are alive before using them
            echo=False,  # Disable SQL logging for better performance
        )

    # Run migrations inside the synchronous connection wrapper runner
    try:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        # Ensure proper cleanup of connections
        await connectable.dispose()
