"""
Application configuration via Pydantic Settings.

All settings are loaded from environment variables (or .env file).
Use `settings` singleton everywhere in the app.
"""
from __future__ import annotations

import json
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────────────
    DATABASE_URL: str
    DATABASE_URL_SYNC: str

    # ── Redis / Celery ────────────────────────────────────────────
    REDIS_URL: str
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str

    # ── Engine tunables ───────────────────────────────────────────
    CYCLE_DETECTION_TIMEOUT_MS: int = 100
    MAX_REFERRAL_DEPTH: int = 3
    REWARD_BASE_AMOUNT: float = 100.00
    VELOCITY_LIMIT: int = 5
    VELOCITY_WINDOW_SECONDS: int = 60
    JWT_SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── CORS ──────────────────────────────────────────────────────
    # Stored as a JSON-encoded list string in env (e.g. '["http://localhost:3000"]')
    CORS_ORIGINS: str = '["http://localhost:3000"]'

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse the JSON-string env var into a Python list."""
        return json.loads(self.CORS_ORIGINS)

    model_config = {"env_file": [".env", "../.env"], "case_sensitive": True}


# ── Singleton — import this everywhere ────────────────────────────
settings = Settings()
