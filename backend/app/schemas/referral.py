"""
Pydantic schemas for referral claim requests/responses.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.referral import ReferralStatus


class ReferralClaimRequest(BaseModel):
    """Body to claim a referral using a referrer's code."""
    new_user_id: UUID
    referrer_code: str = Field(..., min_length=4, max_length=20)
    is_primary: bool = True


class ReferralClaimResponse(BaseModel):
    """
    Full result of a referral claim attempt.
    processing_ms: how long the backend took end-to-end (useful for SLA tracking).
    cycle_path: populated only when a cycle was detected.
    """
    referral_id: UUID
    new_user_id: UUID
    referrer_id: UUID
    status: ReferralStatus
    rejection_reason: Optional[str] = None
    cycle_path: Optional[List[str]] = None
    message: str
    processing_ms: float

    model_config = {"from_attributes": True}


class ReferralOut(BaseModel):
    """Slim view of a referral record."""
    referral_id: UUID
    new_user_id: UUID
    referrer_id: UUID
    status: ReferralStatus
    is_primary: bool
    created_at: datetime

    model_config = {"from_attributes": True}
