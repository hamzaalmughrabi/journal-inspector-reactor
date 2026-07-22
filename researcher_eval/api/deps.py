"""
api/deps.py — FastAPI shared dependencies.
"""
from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from researcher_eval.db.database import get_db


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency: yields an async DB session."""
    async for session in get_db():
        yield session


# Alias for convenience in routers
DB = Depends(get_db_session)
