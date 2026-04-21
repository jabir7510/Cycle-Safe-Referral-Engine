"""
RewardTransaction ORM model.

Each row represents one reward credit event:
  - user_id:      who received the reward
  - referral_id:  which referral triggered it
  - amount:       Decimal credit amount
  - reward_type:  'percentage' | 'fixed'
  - depth_level:  1 = direct referrer, 2 = grand-referrer, etc.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.postgres import Base


class RewardTransaction(Base):
    __tablename__ = "reward_transactions"

    tx_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    referral_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("referrals.referral_id"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reward_type: Mapped[str] = mapped_column(String(20), nullable=False)
    depth_level: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, index=True
    )
