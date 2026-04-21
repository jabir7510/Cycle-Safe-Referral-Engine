"""
Referral ORM model.

A referral represents one edge in the referral DAG:
  new_user -> referrer

Status lifecycle:
  PENDING → VALID | REJECTED_* | EXPIRED

cycle_path stores the detected cycle as a JSON-encoded list of user IDs
so we have a forensic record even after the fact.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.postgres import Base


class ReferralStatus(str, PyEnum):
    PENDING = "pending"
    VALID = "valid"
    REJECTED_CYCLE = "rejected_cycle"
    REJECTED_SELF = "rejected_self"
    REJECTED_VELOCITY = "rejected_velocity"
    REJECTED_DUPLICATE = "rejected_duplicate"
    EXPIRED = "expired"


class Referral(Base):
    __tablename__ = "referrals"

    referral_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    new_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    referrer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    status: Mapped[ReferralStatus] = mapped_column(
        Enum(ReferralStatus), default=ReferralStatus.PENDING, nullable=False, index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cycle_path: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    reward_propagated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    edge_weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, index=True)
