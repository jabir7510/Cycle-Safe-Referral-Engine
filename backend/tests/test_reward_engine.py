from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, Mock

import pytest

from app.services.reward_engine import RewardEngine


@pytest.mark.asyncio
async def test_reward_engine_propagates_rewards_to_ancestors():
    db = AsyncMock()
    db.execute = AsyncMock()
    db.add = Mock()
    db.flush = AsyncMock()
    ancestor_ids = [str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())]

    engine = RewardEngine(db)
    engine._get_ancestors = AsyncMock(return_value=ancestor_ids)

    await engine.propagate(
        referral_id=uuid.uuid4(),
        new_user_id="new-user",
        db=db,
        base_amount=Decimal("100.00"),
    )

    assert db.add.call_count == 3
    assert db.execute.call_count == 1
    db.flush.assert_called_once()


def test_reward_engine_calculates_percentage_rewards():
    engine = RewardEngine(AsyncMock())

    assert engine._calc_reward(1, "percentage", Decimal("100.00")) == Decimal("10.00")
    assert engine._calc_reward(2, "percentage", Decimal("100.00")) == Decimal("5.00")
    assert engine._calc_reward(3, "percentage", Decimal("100.00")) == Decimal("2.00")
