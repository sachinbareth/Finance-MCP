"""
backend/app/database.py
-----------------------
Async SQLAlchemy engine and session factory.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from shared.config import DATABASE_URL

# ─── Engine ────────────────────────────────────────────────────────────────────
engine = create_async_engine(
    DATABASE_URL,
    echo=False,           # Set True to log SQL statements during development
    connect_args={"check_same_thread": False},  # Required for SQLite
)

# ─── Session Factory ───────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,   # Keep objects accessible after commit
)

# ─── Base Model ────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


async def init_db() -> None:
    """Create all tables on startup."""
    from backend.app import models  # noqa: F401 — import to register models
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    """FastAPI dependency: yields an AsyncSession per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
