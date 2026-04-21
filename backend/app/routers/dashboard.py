"""
Dashboard router — /dashboard

GET /dashboard/metrics        — cached aggregate metrics (30s TTL)
GET /dashboard/top-referrers  — top N referrers by valid referral count
"""
from __future__ import annotations

import json
import logging
from decimal import Decimal
from typing import List

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.postgres import get_db
from app.db.redis import get_redis
from app.models.fraud_flag import FraudFlag, FraudType
from app.models.referral import Referral, ReferralStatus
from app.models.reward import RewardTransaction
from app.models.user import User, UserStatus
from app.schemas.dashboard import MetricsResponse, TopReferrer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dashboard", tags=["dashboard"])

METRICS_CACHE_KEY = "metrics:dashboard"
METRICS_TTL = 30  # seconds


def _metrics_query():
    """Build a single round-trip aggregate query for dashboard metrics."""
    return select(
        select(func.count(User.user_id)).scalar_subquery().label("total_users"),
        select(func.count(Referral.referral_id)).scalar_subquery().label("total_referrals"),
        select(func.count(Referral.referral_id))
        .where(Referral.status == ReferralStatus.VALID)
        .scalar_subquery()
        .label("valid_referrals"),
        select(func.count(Referral.referral_id))
        .where(Referral.status.not_in([ReferralStatus.VALID, ReferralStatus.PENDING]))
        .scalar_subquery()
        .label("rejected_referrals"),
        select(func.count(FraudFlag.flag_id)).scalar_subquery().label("fraud_attempts"),
        select(func.coalesce(func.sum(RewardTransaction.amount), Decimal("0.00")))
        .scalar_subquery()
        .label("total_rewards_distributed"),
        select(func.count(User.user_id))
        .where(User.status == UserStatus.ACTIVE)
        .scalar_subquery()
        .label("active_users"),
        select(func.count(User.user_id))
        .where(User.status == UserStatus.FLAGGED)
        .scalar_subquery()
        .label("flagged_users"),
        select(func.count(FraudFlag.flag_id))
        .where(FraudFlag.flag_type == FraudType.CYCLE_ATTEMPT)
        .scalar_subquery()
        .label("cycle_attempts"),
        select(func.count(FraudFlag.flag_id))
        .where(FraudFlag.flag_type == FraudType.VELOCITY_BREACH)
        .scalar_subquery()
        .label("velocity_breaches"),
        select(func.count(FraudFlag.flag_id))
        .where(FraudFlag.flag_type == FraudType.SELF_REFERRAL)
        .scalar_subquery()
        .label("self_referral_attempts"),
    )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(
    db: AsyncSession = Depends(get_db),
    redis_client: aioredis.Redis = Depends(get_redis),
):
    """
    Return aggregated dashboard metrics.
    Results are cached in Redis for 30 seconds to reduce DB load
    under high frontend poll rates.
    """
    # Try cache first
    try:
        cached = await redis_client.get(METRICS_CACHE_KEY)
        if cached:
            return MetricsResponse(**json.loads(cached))
    except Exception as exc:
        logger.warning("Metrics cache read failed: %s", exc)

    metrics_row = (await db.execute(_metrics_query())).mappings().one()

    metrics = MetricsResponse(
        total_users=metrics_row["total_users"] or 0,
        total_referrals=metrics_row["total_referrals"] or 0,
        valid_referrals=metrics_row["valid_referrals"] or 0,
        rejected_referrals=metrics_row["rejected_referrals"] or 0,
        fraud_attempts=metrics_row["fraud_attempts"] or 0,
        total_rewards_distributed=metrics_row["total_rewards_distributed"] or Decimal("0.00"),
        active_users=metrics_row["active_users"] or 0,
        flagged_users=metrics_row["flagged_users"] or 0,
        cycle_attempts=metrics_row["cycle_attempts"] or 0,
        velocity_breaches=metrics_row["velocity_breaches"] or 0,
        self_referral_attempts=metrics_row["self_referral_attempts"] or 0,
    )

    # Cache the result
    try:
        await redis_client.setex(METRICS_CACHE_KEY, METRICS_TTL, metrics.model_dump_json())
    except Exception as exc:
        logger.warning("Metrics cache write failed: %s", exc)

    return metrics


@router.get("/top-referrers", response_model=List[TopReferrer])
async def get_top_referrers(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    """Return the top `limit` users ordered by valid referral count descending."""
    result = await db.execute(
        select(
            User.user_id,
            User.name,
            User.reward_balance,
            func.count(Referral.referral_id).label("referral_count"),
        )
        .join(
            Referral,
            (Referral.referrer_id == User.user_id) & (Referral.status == ReferralStatus.VALID),
            isouter=True,
        )
        .group_by(User.user_id, User.name, User.reward_balance)
        .having(func.count(Referral.referral_id) > 0)
        .order_by(func.count(Referral.referral_id).desc())
        .limit(limit)
    )
    rows = result.all()
    return [
        TopReferrer(
            user_id=str(r.user_id),
            name=r.name,
            referral_count=r.referral_count,
            reward_balance=float(r.reward_balance),
        )
        for r in rows
    ]
