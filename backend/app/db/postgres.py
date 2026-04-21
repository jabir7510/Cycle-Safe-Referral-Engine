"""
Async PostgreSQL connection pool via SQLAlchemy 2.x.

Provides:
  - `engine`            — async engine with tuned pool settings
  - `AsyncSessionLocal` — session factory
  - `Base`              — declarative base for all ORM models
  - `get_db()`          — FastAPI dependency that yields/closes sessions
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# ── Engine ─────────────────────────────────────────────────────────────────────
# pool_size / max_overflow tuned for the workload.
# echo=False for production — flip to True while debugging SQL.
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ── Base model ────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    """Shared declarative base — import and extend in every ORM model."""
    pass


# ── FastAPI dependency ────────────────────────────────────────────────────────
async def get_db() -> AsyncSession:  # type: ignore[override]
    """Yield a DB session, ensuring it is closed on exit."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
