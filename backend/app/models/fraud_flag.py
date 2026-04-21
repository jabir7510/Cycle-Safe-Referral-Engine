"""
FraudFlag ORM model.

Records every detected fraud event for audit and analytics:
  - cycle_attempt    — DAG cycle would have formed
  - self_referral    — user tried to refer themselves
  - velocity_breach  — too many referrals in time window
  - duplicate_attempt — same pair already exists with VALID status
"""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.postgres import Base


class FraudType(str, PyEnum):
    CYCLE_ATTEMPT = "cycle_attempt"
    SELF_REFERRAL = "self_referral"
    VELOCITY_BREACH = "velocity_breach"
    DUPLICATE_ATTEMPT = "duplicate_attempt"


class FraudFlag(Base):
    __tablename__ = "fraud_flags"

    flag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    referrer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    flag_type: Mapped[FraudType] = mapped_column(
        Enum(FraudType), nullable=False, index=True
    )
    details: Mapped[dict] = mapped_column(JSONB, default={}, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, index=True
    )
