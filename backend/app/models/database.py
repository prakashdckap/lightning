"""Database connection and session management."""
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.models.database_models import Base

settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields a database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Create all tables and add new columns to existing tables if needed."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Add pipeline visibility columns if missing (e.g. existing SQLite DBs)
        def add_columns_if_missing(sync_conn):
            from sqlalchemy import text
            for col in ("sam2_used", "ic_used"):
                try:
                    sync_conn.execute(text(f"ALTER TABLE analysis_jobs ADD COLUMN {col} INTEGER"))
                except Exception:
                    pass
            try:
                sync_conn.execute(text("ALTER TABLE analysis_jobs ADD COLUMN prompt TEXT"))
            except Exception:
                pass
        await conn.run_sync(add_columns_if_missing)
