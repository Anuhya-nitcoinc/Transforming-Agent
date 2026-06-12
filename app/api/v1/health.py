from __future__ import annotations

import time
from datetime import UTC, datetime

from fastapi import APIRouter
from redis.asyncio import Redis
from sqlalchemy import text

from app.celery_app import celery_app
from app.config import settings
from app.database import AsyncSessionLocal

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "timestamp": datetime.now(UTC).isoformat(),
        "version": "0.1.0",
    }


@router.get("/health/db")
async def health_db() -> dict[str, float | str]:
    start = time.perf_counter()
    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))
    latency_ms = (time.perf_counter() - start) * 1000
    return {"status": "ok", "latency_ms": round(latency_ms, 2)}


@router.get("/health/redis")
async def health_redis() -> dict[str, float | str]:
    start = time.perf_counter()
    client = Redis.from_url(settings.redis_url, decode_responses=True)
    try:
        await client.ping()
    finally:
        await client.aclose()
    latency_ms = (time.perf_counter() - start) * 1000
    return {"status": "ok", "latency_ms": round(latency_ms, 2)}


@router.get("/health/celery")
async def health_celery() -> dict[str, list[str] | str]:
    inspector = celery_app.control.inspect(timeout=1)
    ping_result = inspector.ping() or {}
    workers = sorted(ping_result.keys())
    return {"status": "ok" if workers else "unavailable", "workers": workers}
