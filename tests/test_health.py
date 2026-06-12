from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_health_returns_ok(async_client) -> None:
    response = await async_client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "timestamp" in payload
    assert payload["version"] == "0.1.0"


@pytest.mark.asyncio
async def test_health_db_returns_ok(async_client) -> None:
    response = await async_client.get("/api/v1/health/db")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert isinstance(payload["latency_ms"], float)


@pytest.mark.asyncio
async def test_health_redis_returns_ok(async_client) -> None:
    response = await async_client.get("/api/v1/health/redis")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert isinstance(payload["latency_ms"], float)
