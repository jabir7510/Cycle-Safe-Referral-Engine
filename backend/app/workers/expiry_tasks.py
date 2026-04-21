"""
Celery tasks — scheduled background jobs.

expire_referrals:
  Run hourly (via beat). Marks VALID referrals past their expires_at as EXPIRED.
  Uses a synchronous SQLAlchemy session (Celery tasks are sync by default).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import create_engine, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.referral import Referral, ReferralStatus
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)
sync_engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def expire_referrals(self) -> str:
    """
    Expire referrals that have passed their expires_at timestamp.
    Runs hourly via Celery Beat.

    Returns a summary string for monitoring / logging.
    """
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC for DB comparison

        with Session(sync_engine) as db:
            result = db.execute(
                update(Referral)
                .where(
                    Referral.expires_at <= now,
                    Referral.status == ReferralStatus.VALID,
                )
                .values(status=ReferralStatus.EXPIRED)
            )
            expired_count = result.rowcount or 0
            if expired_count:
                db.commit()
                logger.info("Expired %d referrals", expired_count)

        return f"Expired {expired_count} referrals"

    except Exception as exc:
        logger.error("expire_referrals task failed: %s", exc)
        raise self.retry(exc=exc)
