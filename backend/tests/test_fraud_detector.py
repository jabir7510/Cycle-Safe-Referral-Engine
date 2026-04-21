from __future__ import annotations

from unittest.mock import AsyncMock, Mock

import pytest

from app.models.fraud_flag import FraudType
from app.services.fraud_detector import FraudCheckResult, FraudDetector


@pytest.fixture()
def redis_client():
    client = AsyncMock()
    client.incr = AsyncMock(return_value=1)
    client.expire = AsyncMock()
    client.get = AsyncMock(return_value=None)
    client.setex = AsyncMock()
    return client


@pytest.fixture()
def db_session():
    db = AsyncMock()
    db.scalar = AsyncMock(return_value=None)
    db.add = Mock()
    db.flush = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_self_referral_short_circuits_and_logs(redis_client, db_session):
    detector = FraudDetector(redis_client)

    result = await detector.run_all_checks("same-user", "same-user", db_session)

    assert result.is_fraud is True
    assert result.fraud_type == FraudType.SELF_REFERRAL
    db_session.add.assert_called_once()


@pytest.mark.asyncio
async def test_velocity_breach_rejects(redis_client, db_session):
    redis_client.incr.return_value = 6
    detector = FraudDetector(redis_client)

    result = await detector.run_all_checks("new-user", "ref-user", db_session)

    assert result.is_fraud is True
    assert result.fraud_type == FraudType.VELOCITY_BREACH
    redis_client.expire.assert_not_called()


@pytest.mark.asyncio
async def test_cache_pair_warms_redis(redis_client):
    detector = FraudDetector(redis_client)

    await detector.cache_pair("new-user", "ref-user")

    redis_client.setex.assert_called_once_with("pair:new-user:ref-user", 86400, "1")
