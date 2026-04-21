"""
Unit tests for the CycleDetector service.

Uses AsyncMock to avoid requiring a live Postgres DB / Redis connections.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock

from app.services.cycle_detector import CycleDetector


@pytest.fixture()
def mock_redis():
    r = AsyncMock()
    r.smembers = AsyncMock(return_value=set())
    r.sadd = AsyncMock()
    r.expire = AsyncMock()
    r.delete = AsyncMock()
    return r


@pytest.fixture()
def mock_db():
    db = AsyncMock()
    return db


# ── Self-referral ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_self_referral_is_cycle(mock_redis, mock_db):
    detector = CycleDetector(mock_redis, mock_db)
    is_cycle, path = await detector.would_create_cycle("user-A", "user-A")
    assert is_cycle is True
    assert "user-A" in path


# ── Cache hit — cycle present ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_cache_hit_returns_cycle(mock_redis, mock_db):
    mock_redis.smembers = AsyncMock(return_value={"user-A"})

    # Mock Postgres CTE query for path retrieval
    mock_result = AsyncMock()
    # It returns a single row with the path payload from the CTE
    mock_result.fetchone = lambda: (["user-B", "user-A"],)
    mock_db.execute = AsyncMock(return_value=mock_result)

    detector = CycleDetector(mock_redis, mock_db)
    is_cycle, path = await detector.would_create_cycle("user-A", "user-B")
    assert is_cycle is True
    # The expected output prepends the new user id to the CTE path to complete the loop
    assert path == ["user-A", "user-B", "user-A"]


# ── Cache hit — no cycle ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_cache_hit_no_cycle(mock_redis, mock_db):
    mock_redis.smembers = AsyncMock(return_value={"user-C", "user-D"})

    detector = CycleDetector(mock_redis, mock_db)
    is_cycle, path = await detector.would_create_cycle("user-A", "user-B")
    assert is_cycle is False
    assert path == []


# ── Commit edge updates cache ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_commit_edge_updates_cache(mock_redis, mock_db):
    mock_redis.smembers = AsyncMock(return_value={"user-root"})

    detector = CycleDetector(mock_redis, mock_db)
    await detector.commit_edge("user-new", "user-parent")

    mock_redis.sadd.assert_called_once()
    mock_redis.expire.assert_called_once()


# ── DB failure → safe reject ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_db_failure_safe_reject(mock_redis, mock_db):
    """On Postgres error, cycle detector should default to rejecting (fail-safe)."""
    mock_redis.smembers = AsyncMock(return_value=set())  # cache miss

    mock_db.execute = AsyncMock(side_effect=Exception("Postgres connection failed"))

    detector = CycleDetector(mock_redis, mock_db)
    is_cycle, path = await detector.would_create_cycle("user-A", "user-B")
    assert is_cycle is True  # Fail-safe: reject

