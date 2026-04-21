"""
Fraud router — /fraud

GET /fraud/flags — paginated list of fraud flag records with optional type filter.
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.postgres import get_db
from app.models.fraud_flag import FraudFlag
from app.schemas.dashboard import FraudFlagOut

router = APIRouter(prefix="/fraud", tags=["fraud"])


@router.get("/flags", response_model=List[FraudFlagOut])
async def get_fraud_flags(
    skip: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(default=50, le=200, description="Page size (max 200)"),
    flag_type: Optional[str] = Query(default=None, description="Filter by fraud type"),
    resolved: Optional[bool] = Query(default=None, description="Filter by resolved status"),
    db: AsyncSession = Depends(get_db),
):
    """
    List fraud flags ordered by creation time (newest first).
    Supports filtering by flag_type and resolved status.
    """
    query = (
        select(FraudFlag)
        .order_by(FraudFlag.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    if flag_type:
        query = query.where(FraudFlag.flag_type == flag_type)
    if resolved is not None:
        query = query.where(FraudFlag.resolved == resolved)

    flags = await db.scalars(query)
    return [
        FraudFlagOut(
            flag_id=str(f.flag_id),
            user_id=str(f.user_id),
            referrer_id=str(f.referrer_id) if f.referrer_id else None,
            flag_type=f.flag_type.value,
            details=f.details,
            resolved=f.resolved,
            created_at=f.created_at.isoformat(),
        )
        for f in flags
    ]
