"""
core/cache.py — Two-level cache: Redis (fast, TTL-based) + PostgreSQL (persistent).
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import redis.asyncio as aioredis

from researcher_eval.config import settings

logger = logging.getLogger(__name__)

# ── Redis connection pool ─────────────────────────────────────────────────────
_redis_pool: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_pool


# ── Cache helpers ─────────────────────────────────────────────────────────────
def make_cache_key(prefix: str, **kwargs) -> str:
    raw = json.dumps(kwargs, sort_keys=True)
    digest = hashlib.md5(raw.encode()).hexdigest()[:16]
    return f"scopus:{prefix}:{digest}"


class CacheManager:
    """
    Unified cache interface:
    1. Check Redis (fast, in-memory, TTL-based)
    2. If miss → check PostgreSQL (persistent, no TTL for historical data)
    3. On fetch → populate both layers
    """

    def __init__(self, ttl_seconds: int = settings.cache_ttl_seconds):
        self.ttl = ttl_seconds

    async def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Try Redis first, then PostgreSQL."""
        # Layer 1: Redis
        try:
            r = await get_redis()
            cached = await r.get(key)
            if cached:
                logger.debug(f"Cache HIT (Redis): {key[:40]}")
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Redis GET failed: {e}")

        # Layer 2: PostgreSQL
        try:
            data = await self._pg_get(key)
            if data:
                logger.debug(f"Cache HIT (PG): {key[:40]}")
                # Re-populate Redis
                await self._redis_set(key, data)
                return data
        except Exception as e:
            logger.warning(f"PG cache GET failed: {e}")

        return None

    async def set(self, key: str, value: Dict[str, Any], endpoint: str = "") -> None:
        """Write to both Redis and PostgreSQL."""
        await self._redis_set(key, value)
        await self._pg_set(key, value, endpoint)

    async def _redis_set(self, key: str, value: Dict[str, Any]) -> None:
        try:
            r = await get_redis()
            await r.setex(key, self.ttl, json.dumps(value, default=str))
        except Exception as e:
            logger.warning(f"Redis SET failed: {e}")

    async def _pg_get(self, key: str) -> Optional[Dict[str, Any]]:
        from researcher_eval.db.database import get_db_context
        from researcher_eval.db.models import ScopusCache
        from sqlalchemy import select

        async with get_db_context() as db:
            result = await db.execute(
                select(ScopusCache).where(ScopusCache.cache_key == key)
            )
            row = result.scalar_one_or_none()
            if row:
                # Check expiry
                if row.expires_at and row.expires_at < datetime.now(timezone.utc):
                    await db.delete(row)
                    return None
                return row.response_data
        return None

    async def _pg_set(self, key: str, value: Dict[str, Any], endpoint: str = "") -> None:
        from researcher_eval.db.database import get_db_context
        from researcher_eval.db.models import ScopusCache
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self.ttl)

        async with get_db_context() as db:
            stmt = pg_insert(ScopusCache).values(
                cache_key=key,
                response_data=value,
                endpoint=endpoint,
                expires_at=expires_at,
            ).on_conflict_do_update(
                index_elements=["cache_key"],
                set_={"response_data": value, "expires_at": expires_at},
            )
            await db.execute(stmt)

    async def invalidate(self, key: str) -> None:
        """Remove from both layers."""
        try:
            r = await get_redis()
            await r.delete(key)
        except Exception:
            pass


# Module-level singleton
cache = CacheManager()
