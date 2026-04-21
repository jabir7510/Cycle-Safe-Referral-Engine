"""
RewardEngine — multi-level reward propagation via PostgreSQL ancestry traversal.

Level rates (configurable):
  Level 1 (direct referrer):    10%
  Level 2 (grand-referrer):      5%
  Level 3 (great-grand-referrer): 2%

For each valid referral, we walk up the DAG (up to MAX_REFERRAL_DEPTH) and
credit each non-flagged ancestor proportionally.

All DB writes use a single flush() to minimize round-trips.
"""
from __future__ import annotations

import logging
import uuid
from decimal import Decimal
from typing import Literal, List

from sqlalchemy import case, update, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.reward import RewardTransaction
from app.models.user import User

logger = logging.getLogger(__name__)

# Reward rates per depth level (fraction of base_amount)
LEVEL_RATES: dict[int, float] = {1: 0.10, 2: 0.05, 3: 0.02}


class RewardEngine:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def propagate(
        self,
        referral_id: uuid.UUID,
        new_user_id: str,
        db: AsyncSession,
        max_depth: int | None = None,
        reward_type: Literal["percentage", "fixed"] = "percentage",
        base_amount: Decimal | None = None,
    ) -> None:
        """
        Walk the referral chain up to `max_depth` levels.
        For each valid (non-flagged) ancestor, calculate and persist a RewardTransaction
        and increment the user's reward_balance in one SQL UPDATE.
        """
        max_depth = max_depth or settings.MAX_REFERRAL_DEPTH
        base_amount = base_amount or Decimal(str(settings.REWARD_BASE_AMOUNT))

        ancestors: List[str] = await self._get_ancestors(new_user_id, max_depth, db)
        if not ancestors:
            logger.info("No valid ancestors found for user %s — skipping reward propagation", new_user_id)
            return

        balance_cases: list[tuple[object, Decimal]] = []

        for depth, ancestor_id in enumerate(ancestors, start=1):
            amount = self._calc_reward(depth, reward_type, base_amount)
            if amount <= Decimal("0"):
                continue
            ancestor_uuid = uuid.UUID(ancestor_id)

            # Create reward ledger entry
            tx = RewardTransaction(
                tx_id=uuid.uuid4(),
                user_id=ancestor_uuid,
                referral_id=referral_id,
                amount=amount,
                reward_type=reward_type,
                depth_level=depth,
            )
            db.add(tx)
            balance_cases.append((User.user_id == ancestor_uuid, amount))

        if balance_cases:
            # One balance update statement across all impacted ancestors.
            await db.execute(
                update(User)
                .where(User.user_id.in_([uuid.UUID(ancestor_id) for ancestor_id in ancestors]))
                .values(
                    reward_balance=User.reward_balance + case(
                        *balance_cases,
                        else_=Decimal("0.00"),
                    )
                )
            )

        await db.flush()
        logger.info(
            "Rewards propagated for referral %s — %d ancestor(s) credited",
            referral_id,
            len(ancestors),
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _calc_reward(
        self,
        depth: int,
        reward_type: str,
        base_amount: Decimal,
    ) -> Decimal:
        """Calculate reward amount for the given depth level."""
        rate = LEVEL_RATES.get(depth, 0.0)
        if reward_type == "percentage":
            return (base_amount * Decimal(str(rate))).quantize(Decimal("0.01"))
        # Fixed mode: rate IS the amount per level
        return Decimal(str(rate)).quantize(Decimal("0.01"))

    async def _get_ancestors(self, user_id: str, depth: int, db: AsyncSession) -> List[str]:
        """
        Query Postgres for ancestors up to `depth` hops via User.referrer_id.
        Skips flagged users to avoid rewarding fraudsters.
        Returns list ordered by ascending hop count (nearest first).
        """
        query = text("""
        WITH RECURSIVE referral_path AS (
            SELECT referrer_id AS ancestor_id, 1 AS hop
            FROM users
            WHERE user_id = :user_id AND referrer_id IS NOT NULL

            UNION ALL

            SELECT u.referrer_id, p.hop + 1
            FROM users u
            JOIN referral_path p ON u.user_id = p.ancestor_id
            WHERE u.referrer_id IS NOT NULL AND p.hop < :depth
        )
        SELECT p.ancestor_id
        FROM referral_path p
        JOIN users u ON u.user_id = p.ancestor_id
        WHERE lower(u.status::text) != 'flagged'
        ORDER BY p.hop ASC
        LIMIT 10;
        """)
        try:
            result = await db.execute(query, {"user_id": user_id, "depth": depth})
            # Fetch directly as strings. The CTE orders by hop.
            return [str(row[0]) for row in result.fetchall()]
        except Exception as exc:
            logger.error("Failed to get ancestors from Postgres CTE: %s", exc)
            return []
