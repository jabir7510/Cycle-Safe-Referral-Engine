"""
FraudDetector — lightweight, composable fraud checks.

Checks are run concurrently via sequential short-circuit:
  1. Self-referral:  O(1) string compare
  2. Velocity:       O(1) Redis INCR + EXPIRE
  3. Duplicate:      O(1) Redis GET → O(log n) DB query on miss

Each check returns a `FraudCheckResult` dataclass.
The first failing check causes _log_flag() to persist a FraudFlag row, then returns early.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Optional

import redis.asyncio as aioredis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.fraud_flag import FraudFlag, FraudType
from app.models.referral import Referral, ReferralStatus

logger = logging.getLogger(__name__)


@dataclass
class FraudCheckResult:
    is_fraud: bool
    fraud_type: Optional[FraudType] = None
    rejection_reason: Optional[str] = None
    details: Optional[dict] = None


class FraudDetector:
    def __init__(self, redis_client: aioredis.Redis) -> None:
        self.redis = redis_client

    # ── Orchestrator ──────────────────────────────────────────────────────────

    async def run_all_checks(
        self,
        new_user_id: str,
        referrer_id: str,
        db: AsyncSession,
    ) -> FraudCheckResult:
        """
        Run all fraud checks in order (cheapest first).
        Returns on first positive match.
        """
        checks = (
            lambda: self._check_self_referral(new_user_id, referrer_id),
            lambda: self._check_velocity(referrer_id),
            lambda: self._check_duplicate(new_user_id, referrer_id, db),
        )
        for run_check in checks:
            result = await run_check()
            if result.is_fraud:
                await self._log_flag(result, new_user_id, referrer_id, db)
                return result
        return FraudCheckResult(is_fraud=False)

    # ── Individual checks ─────────────────────────────────────────────────────

    async def _check_self_referral(
        self, new_user_id: str, referrer_id: str
    ) -> FraudCheckResult:
        if new_user_id == referrer_id:
            return FraudCheckResult(
                is_fraud=True,
                fraud_type=FraudType.SELF_REFERRAL,
                rejection_reason="User attempted to refer themselves",
                details={"user_id": new_user_id},
            )
        return FraudCheckResult(is_fraud=False)

    async def _check_velocity(self, referrer_id: str) -> FraudCheckResult:
        """
        Sliding-window rate limit via Redis INCR.

        Key: velocity:{referrer_id}
        On first INCR the key is set with EXPIRE = VELOCITY_WINDOW_SECONDS.
        If count exceeds VELOCITY_LIMIT → fraud.
        """
        key = f"velocity:{referrer_id}"
        try:
            count = await self.redis.incr(key)
            if count == 1:
                await self.redis.expire(key, settings.VELOCITY_WINDOW_SECONDS)
            if count > settings.VELOCITY_LIMIT:
                return FraudCheckResult(
                    is_fraud=True,
                    fraud_type=FraudType.VELOCITY_BREACH,
                    rejection_reason=(
                        f"Exceeded {settings.VELOCITY_LIMIT} referrals "
                        f"per {settings.VELOCITY_WINDOW_SECONDS}s"
                    ),
                    details={"referrer_id": referrer_id, "count": count},
                )
        except Exception as exc:
            logger.warning("Redis velocity check failed (non-blocking): %s", exc)
        return FraudCheckResult(is_fraud=False)

    async def _check_duplicate(
        self, new_user_id: str, referrer_id: str, db: AsyncSession
    ) -> FraudCheckResult:
        """
        Detect duplicate referral pairs.

        Fast path: Redis GET on pair key (populated after first confirmed pair).
        Slow path: SQL SELECT WHERE new_user_id + referrer_id + status=VALID.
        """
        cache_key = f"pair:{new_user_id}:{referrer_id}"
        try:
            if await self.redis.get(cache_key):
                return FraudCheckResult(
                    is_fraud=True,
                    fraud_type=FraudType.DUPLICATE_ATTEMPT,
                    rejection_reason="Referral pair already exists (cache)",
                    details={"pair": f"{new_user_id}->{referrer_id}"},
                )
        except Exception:
            pass

        existing = await db.scalar(
            select(Referral).where(
                Referral.new_user_id == new_user_id,
                Referral.referrer_id == referrer_id,
                Referral.status == ReferralStatus.VALID,
            )
        )
        if existing:
            # Populate cache for future O(1) lookups
            await self.cache_pair(new_user_id, referrer_id)
            return FraudCheckResult(
                is_fraud=True,
                fraud_type=FraudType.DUPLICATE_ATTEMPT,
                rejection_reason="Referral already exists between these users",
                details={"pair": f"{new_user_id}->{referrer_id}"},
            )
        return FraudCheckResult(is_fraud=False)

    # ── Persistence ───────────────────────────────────────────────────────────

    async def _log_flag(
        self,
        result: FraudCheckResult,
        user_id: str,
        referrer_id: str,
        db: AsyncSession,
    ) -> None:
        """Persist a FraudFlag row for audit trail (non-blocking on error)."""
        flag = FraudFlag(
            flag_id=uuid.uuid4(),
            user_id=user_id,
            referrer_id=referrer_id,
            flag_type=result.fraud_type,
            details=result.details or {},
        )
        db.add(flag)
        try:
            await db.flush()
        except Exception as exc:
            logger.error("Failed to persist fraud flag: %s", exc)

    async def cache_pair(self, new_user_id: str, referrer_id: str, ttl_seconds: int = 86400) -> None:
        """Warm the duplicate-pair cache after a confirmed valid referral."""
        try:
            await self.redis.setex(f"pair:{new_user_id}:{referrer_id}", ttl_seconds, "1")
        except Exception as exc:
            logger.warning("Failed to cache referral pair %s -> %s: %s", new_user_id, referrer_id, exc)
