"""
ReferralService — orchestrates the full referral claim pipeline.

Pipeline (in order):
  1. Lookup referrer by code (O(1) indexed query)
  2. Run fraud checks (self-ref / velocity / duplicate)
  3. Run cycle detection (Redis → Neo4j)
  4. If valid: persist edge in Postgres + Neo4j, update cache, propagate rewards
  5. Broadcast result via WebSocket (caller's responsibility via bg task)

processing_ms is recorded for every path (SLA visibility).
"""
from __future__ import annotations

import logging
import time
import uuid

import redis.asyncio as aioredis
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fraud_flag import FraudFlag, FraudType
from app.models.referral import Referral, ReferralStatus
from app.models.user import User, UserStatus
from app.schemas.referral import ReferralClaimRequest, ReferralClaimResponse
from app.services.cycle_detector import CycleDetector
from app.services.fraud_detector import FraudDetector
from app.services.reward_engine import RewardEngine

logger = logging.getLogger(__name__)


class ReferralService:
    def __init__(
        self,
        db: AsyncSession,
        redis_client: aioredis.Redis,
    ) -> None:
        self.db = db
        # Sub-services initialised here (per-request lifecycle)
        self.cycle_detector = CycleDetector(redis_client, db)
        self.fraud_detector = FraudDetector(redis_client)
        self.reward_engine = RewardEngine(db)

    async def claim(self, payload: ReferralClaimRequest) -> ReferralClaimResponse:
        """
        Full referral claim pipeline.
        Returns a `ReferralClaimResponse` for every path (accepted or rejected).
        """
        start_ms = time.monotonic() * 1000

        # ── Step 1: Resolve referrer ──────────────────────────────────────────
        referrer = await self.db.scalar(
            select(User).where(User.referral_code == payload.referrer_code)
        )
        if not referrer:
            return ReferralClaimResponse(
                referral_id=uuid.uuid4(),
                new_user_id=payload.new_user_id,
                referrer_id=uuid.uuid4(),
                status=ReferralStatus.REJECTED_CYCLE,
                rejection_reason="Referrer not found",
                message="Invalid referral code",
                processing_ms=self._elapsed(start_ms),
            )

        new_uid = str(payload.new_user_id)
        ref_uid = str(referrer.user_id)

        # ── Step 2: Fraud checks ──────────────────────────────────────────────
        fraud = await self.fraud_detector.run_all_checks(new_uid, ref_uid, self.db)
        if fraud.is_fraud:
            referral = Referral(
                referral_id=uuid.uuid4(),
                new_user_id=payload.new_user_id,
                referrer_id=referrer.user_id,
                status=self._fraud_to_status(fraud.fraud_type),
                rejection_reason=fraud.rejection_reason,
                is_primary=payload.is_primary,
            )
            self.db.add(referral)
            await self.db.commit()
            return ReferralClaimResponse(
                referral_id=referral.referral_id,
                new_user_id=payload.new_user_id,
                referrer_id=referrer.user_id,
                status=referral.status,
                rejection_reason=fraud.rejection_reason,
                message=f"Rejected: {fraud.rejection_reason}",
                processing_ms=self._elapsed(start_ms),
            )

        # ── Step 3: Cycle detection ───────────────────────────────────────────
        is_cycle, cycle_path = await self.cycle_detector.would_create_cycle(new_uid, ref_uid)
        if is_cycle:
            referral = Referral(
                referral_id=uuid.uuid4(),
                new_user_id=payload.new_user_id,
                referrer_id=referrer.user_id,
                status=ReferralStatus.REJECTED_CYCLE,
                rejection_reason="Cycle detected in referral chain",
                cycle_path=str(cycle_path),
                is_primary=payload.is_primary,
            )
            self.db.add(referral)

            # Flag this user for manual review
            self.db.add(
                FraudFlag(
                    flag_id=uuid.uuid4(),
                    user_id=payload.new_user_id,
                    referrer_id=referrer.user_id,
                    flag_type=FraudType.CYCLE_ATTEMPT,
                    details={"cycle_path": cycle_path},
                )
            )

            # Demote to root node (breaks the DAG chain attempt)
            await self.db.execute(
                update(User)
                .where(User.user_id == payload.new_user_id)
                .values(status=UserStatus.FLAGGED, is_root=True, referrer_id=None)
            )

            await self.db.commit()
            return ReferralClaimResponse(
                referral_id=referral.referral_id,
                new_user_id=payload.new_user_id,
                referrer_id=referrer.user_id,
                status=ReferralStatus.REJECTED_CYCLE,
                rejection_reason="Cycle detected",
                cycle_path=cycle_path,
                message=f"Cycle detected: {' → '.join(cycle_path)}",
                processing_ms=self._elapsed(start_ms),
            )

        # ── Step 4: Commit valid edge ─────────────────────────────────────────
        referral_id = uuid.uuid4()
        referral = Referral(
            referral_id=referral_id,
            new_user_id=payload.new_user_id,
            referrer_id=referrer.user_id,
            status=ReferralStatus.VALID,
            is_primary=payload.is_primary,
        )
        self.db.add(referral)

        # Update Postgres user row
        await self.db.execute(
            update(User)
            .where(User.user_id == payload.new_user_id)
            .values(referrer_id=referrer.user_id)
        )

        # Update ancestor cache for future cycle checks
        await self.cycle_detector.commit_edge(new_uid, ref_uid)

        # Propagate multi-level rewards
        await self.reward_engine.propagate(referral_id, new_uid, self.db)
        referral.reward_propagated = True
        await self.fraud_detector.cache_pair(new_uid, ref_uid)

        await self.db.commit()

        return ReferralClaimResponse(
            referral_id=referral.referral_id,
            new_user_id=payload.new_user_id,
            referrer_id=referrer.user_id,
            status=ReferralStatus.VALID,
            message="Referral accepted and rewards distributed",
            processing_ms=self._elapsed(start_ms),
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _elapsed(start_ms: float) -> float:
        return round(time.monotonic() * 1000 - start_ms, 2)

    @staticmethod
    def _fraud_to_status(fraud_type: FraudType | None) -> ReferralStatus:
        mapping = {
            FraudType.SELF_REFERRAL: ReferralStatus.REJECTED_SELF,
            FraudType.VELOCITY_BREACH: ReferralStatus.REJECTED_VELOCITY,
            FraudType.DUPLICATE_ATTEMPT: ReferralStatus.REJECTED_DUPLICATE,
        }
        return mapping.get(fraud_type, ReferralStatus.REJECTED_CYCLE)
