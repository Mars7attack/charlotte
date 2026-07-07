from __future__ import annotations

from fastapi import APIRouter
from redis import Redis
from sqlalchemy import text

from charlotte.config.settings import get_settings
from charlotte.persistence.db import SessionLocal
from charlotte.second_brain.store import SecondBrainStore

router = APIRouter(tags=["health"])


@router.get("/health")
def get_health() -> dict[str, object]:
    settings = get_settings()
    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    redis_client = Redis.from_url(settings.redis_url)
    redis_client.ping()
    second_brain = SecondBrainStore(settings.second_brain_path)
    second_brain.boot()
    second_brain_status = second_brain.verify_store()
    return {
        "status": "ok",
        "environment": settings.environment,
        "services": {
            "database": "ok",
            "redis": "ok",
            "second_brain": second_brain_status,
        },
    }
