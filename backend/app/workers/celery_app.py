"""
Celery application configuration.

Brokers and results use Redis (separate DBs to avoid key collisions).
Includes scheduled beat task for hourly referral expiry.
"""
from __future__ import annotations

from celery import Celery

from app.config import settings

celery_app = Celery(
    "referral_engine",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.expiry_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=2,
    beat_schedule={
        "expire-old-referrals": {
            "task": "app.workers.expiry_tasks.expire_referrals",
            "schedule": 3600.0,  # every hour
        },
    },
)
