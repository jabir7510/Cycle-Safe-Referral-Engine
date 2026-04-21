"""
Pydantic schemas for the dashboard API (metrics, top referrers, fraud flags).
"""
from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class MetricsResponse(BaseModel):
    """Aggregated real-time metrics shown on the dashboard."""
    total_users: int
    total_referrals: int
    valid_referrals: int
    rejected_referrals: int
    fraud_attempts: int
    total_rewards_distributed: Decimal
    active_users: int
    flagged_users: int
    cycle_attempts: int
    velocity_breaches: int
    self_referral_attempts: int


class TopReferrer(BaseModel):
    """Leaderboard entry for a top referrer."""
    user_id: str
    name: str
    referral_count: int
    reward_balance: float


class FraudFlagOut(BaseModel):
    """Public view of a fraud flag record."""
    flag_id: str
    user_id: str
    referrer_id: Optional[str]
    flag_type: str
    details: dict
    resolved: bool
    created_at: str
