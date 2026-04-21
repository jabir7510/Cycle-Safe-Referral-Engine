from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from app.routers.user import create_user
from app.schemas.user import UserCreate
from app.models.user import UserStatus


@pytest.mark.asyncio
async def test_create_user_rejects_duplicate_email():
    existing = SimpleNamespace(email="duplicate@example.com")
    db = AsyncMock()
    db.scalar = AsyncMock(return_value=existing)

    with pytest.raises(HTTPException) as exc:
        await create_user(
            UserCreate(email="duplicate@example.com", name="Duplicate", password="Referral123!"),
            db=db,
        )

    assert exc.value.status_code == 409
    assert "already exists" in exc.value.detail


@pytest.mark.asyncio
async def test_create_user_returns_created_user():
    db = AsyncMock()
    db.scalar = AsyncMock(side_effect=[None, None])
    db.add = Mock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    result = await create_user(
        UserCreate(email="new@example.com", name="New User", password="Referral123!"),
        db=db,
    )

    assert result.email == "new@example.com"
    assert result.status == UserStatus.ACTIVE
    assert result.reward_balance == Decimal("0.00")
    assert result.password_hash != "Referral123!"
