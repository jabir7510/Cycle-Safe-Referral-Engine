"""
CycleDetector — O(1) cache-first cycle detection for the referral DAG.

Strategy:
  1. Self-referral shortcut (instant).
  2. Redis SET cache: each user tracks their ancestor IDs.
     If new_user_id is in referrer's ancestor set → cycle.
  3. Postgres Recursive CTE fallback when cache is cold.

On a valid edge commit, the new user's ancestor cache is updated to include
all of the referrer's ancestors + the referrer itself.
"""
from __future__ import annotations

import logging
from typing import List, Tuple

import redis.asyncio as aioredis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# Redis key template — stores SET of ancestor user_id strings
ANCESTOR_KEY = "ancestors:{user_id}"
TTL = 3600  # 1 hour TTL per cache entry


class CycleDetector:
    def __init__(self, redis_client: aioredis.Redis, db: AsyncSession) -> None:
        self.redis = redis_client
        self.db = db

    # ── Public API ────────────────────────────────────────────────────────────

    async def would_create_cycle(
        self, new_user_id: str, referrer_id: str
    ) -> Tuple[bool, List[str]]:
        """
        Return (is_cycle, cycle_path).

        Fast path:  Redis ancestor cache (SET membership O(1))
        Slow path:  Postgres Recursive CTE
        Fail-safe:  On DB error → reject (safe default)
        """
        # 1. Self-referral is always a cycle
        if new_user_id == referrer_id:
            return True, [new_user_id]

        # 2. Check Redis cache
        cache_key = ANCESTOR_KEY.format(user_id=referrer_id)
        try:
            cached = {
                member.decode() if isinstance(member, bytes) else member
                for member in await self.redis.smembers(cache_key)
            }
            if cached:
                if new_user_id in cached:
                    # Cache says cycle — fetch actual path from Postgres for the response
                    path = await self._get_path_postgres(new_user_id, referrer_id)
                    return True, path
                return False, []
        except Exception as exc:
            logger.warning("Redis ancestor cache error (falling back to Postgres): %s", exc)

        # 3. Postgres recursive CTE
        return await self._check_path_postgres(new_user_id, referrer_id)

    async def commit_edge(self, new_user_id: str, referrer_id: str) -> None:
        """
        After a valid referral is recorded, update the ancestor cache for new_user.
        new_user inherits all of referrer's ancestors + referrer itself.
        """
        try:
            ref_key = ANCESTOR_KEY.format(user_id=referrer_id)
            ref_ancestors = await self.redis.smembers(ref_key)

            # Convert bytes to strings if needed
            to_add = [adj.decode() if isinstance(adj, bytes) else adj for adj in ref_ancestors]
            to_add.append(referrer_id)

            new_user_key = ANCESTOR_KEY.format(user_id=new_user_id)
            if to_add:
                await self.redis.sadd(new_user_key, *to_add)
                await self.redis.expire(new_user_key, TTL)
        except Exception as exc:
            # Non-critical — graph will still be checked via Postgres on next request
            logger.warning("Ancestor cache update failed (non-critical): %s", exc)

    async def invalidate_user(self, user_id: str) -> None:
        """Remove a user's ancestor cache (e.g. after status change)."""
        try:
            await self.redis.delete(ANCESTOR_KEY.format(user_id=user_id))
        except Exception:
            pass

    # ── Private Postgres helpers ──────────────────────────────────────────────

    async def _check_path_postgres(
        self, new_user_id: str, referrer_id: str
    ) -> Tuple[bool, List[str]]:
        """
        Detect cycle via Postgres Recursive CTE.

        A cycle exists if setting new_user.referrer_id = referrer_id creates a loop.
        This means traversing upwards from referrer_id reaches new_user_id.
        """
        query = text("""
        WITH RECURSIVE ancestors AS (
            SELECT user_id, referrer_id, ARRAY[user_id::text] AS path, 1 AS depth
            FROM users
            WHERE user_id = :referrer_id

            UNION ALL

            SELECT u.user_id, u.referrer_id, a.path || u.user_id::text, a.depth + 1
            FROM users u
            JOIN ancestors a ON a.referrer_id = u.user_id
            WHERE a.depth < 20  -- Prevent runaway queries
        )
        SELECT path FROM ancestors WHERE user_id = :new_user_id LIMIT 1;
        """)
        try:
            result = await self.db.execute(
                query, {"referrer_id": referrer_id, "new_user_id": new_user_id}
            )
            row = result.fetchone()
            if row:
                # Path found, loop exists
                path = [str(node) for node in row[0]]
                # The CTE builds path from referrer upwards to new_user.
                # To represent the full loop including the exact edge causing the cycle:
                # new_user -> referrer -> ... -> new_user
                return True, [new_user_id] + path
            return False, []
        except Exception as exc:
            logger.error("Postgres cycle check failed — defaulting to REJECT: %s", exc)
            return True, []

    async def _get_path_postgres(self, new_user_id: str, referrer_id: str) -> List[str]:
        """Retrieve the actual path for cycle reporting."""
        is_cycle, path = await self._check_path_postgres(new_user_id, referrer_id)
        if is_cycle and path:
            return path
        return [new_user_id, referrer_id]
