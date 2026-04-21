"""
Redis async connection pool.

Uses hiredis for faster parsing.
`get_redis()` is a FastAPI dependency that returns a connected Redis client.
"""
from __future__ import annotations

import redis.asyncio as aioredis

from app.config import settings

# ── Shared connection pool ─────────────────────────────────────────────────────
redis_pool = aioredis.ConnectionPool.from_url(
    settings.REDIS_URL,
    max_connections=50,
    decode_responses=True,
)


async def get_redis() -> aioredis.Redis:
    """Return a Redis client backed by the shared pool."""
    return aioredis.Redis(connection_pool=redis_pool)
