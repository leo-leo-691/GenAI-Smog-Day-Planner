"""Unit tests for Open-Meteo async client, caching, and retry logic."""

import json

import httpx
import pytest

from core.config import Settings
from services.aqi_client import (
    LocationNotFoundError,
    OpenMeteoClient,
    TTLCache,
    UpstreamServiceError,
)


def test_ttl_cache_eviction_and_expiry(monkeypatch: pytest.MonkeyPatch) -> None:
    """TTLCache evicts oldest entry on capacity and expires after TTL."""
    now = [100.0]
    monkeypatch.setattr("services.aqi_client.time.monotonic", lambda: now[0])

    cache: TTLCache[str] = TTLCache(ttl_seconds=60, max_entries=2)
    cache.set("a", "1")
    cache.set("b", "2")
    cache.set("c", "3")
    assert cache.get("a") is None
    assert cache.get("b") == "2"

    now[0] = 161.0
    assert cache.get("b") is None


@pytest.mark.asyncio
async def test_resolve_city_and_cache_hit(settings: Settings) -> None:
    """Geocoding resolves city and serves repeat lookups from cache."""
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "name": "New Delhi",
                        "country": "India",
                        "admin1": "Delhi",
                        "latitude": 28.6139,
                        "longitude": 77.209,
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = OpenMeteoClient(settings, http_client=http_client)
        loc1 = await client.resolve_city("New Delhi")
        loc2 = await client.resolve_city("new delhi")

    assert loc1.name == "New Delhi"
    assert loc2.latitude == 28.6139
    assert calls == 1


@pytest.mark.asyncio
async def test_resolve_city_not_found(settings: Settings) -> None:
    """Missing geocoding results raise LocationNotFoundError."""
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json={"results": []}))
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = OpenMeteoClient(settings, http_client=http_client)
        with pytest.raises(LocationNotFoundError):
            await client.resolve_city("AtlantisUnknownCity")


@pytest.mark.asyncio
async def test_fetch_air_quality_retries_and_caches(settings: Settings) -> None:
    """Air quality fetch retries transient 503, slices 24h points, and caches."""
    attempts = 0
    hourly_times = [f"2026-11-27T{h:02d}:00" for h in range(24)] + [
        f"2026-11-28T{h:02d}:00" for h in range(6)
    ]

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, json={"error": "busy"})
        payload = {
            "timezone": "Asia/Kolkata",
            "current": {
                "time": "2026-11-27T08:00",
                "us_aqi": 212,
                "pm2_5": 118.4,
                "pm10": 185.0,
                "nitrogen_dioxide": 54.2,
            },
            "hourly": {
                "time": hourly_times,
                "us_aqi": [180 + (i % 6) * 5 for i in range(30)],
                "pm2_5": [95.0 for _ in range(30)],
                "pm10": [150.0 for _ in range(30)],
                "nitrogen_dioxide": [40.0 for _ in range(30)],
            },
        }
        return httpx.Response(200, content=json.dumps(payload).encode("utf-8"))

    transport = httpx.MockTransport(handler)
    retry_cfg = settings.model_copy(update={"http_max_retries": 2})
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = OpenMeteoClient(retry_cfg, http_client=http_client)
        first = await client.fetch_air_quality(28.6139, 77.209, "Delhi", "India")
        second = await client.fetch_air_quality(28.6141, 77.2091, "Delhi", "India")

    assert attempts == 2
    assert first.cached is False
    assert first.current_us_aqi == 212.0
    assert len(first.hourly) == 22  # 08:00 to 23:00 (16) + 6 hours next day
    assert first.hourly[0].hour == 8
    assert second.cached is True


@pytest.mark.asyncio
async def test_fetch_air_quality_exhausts_retries(settings: Settings) -> None:
    """Persistent upstream failure raises UpstreamServiceError."""
    transport = httpx.MockTransport(lambda _req: httpx.Response(502, json={"error": "bad gateway"}))
    fail_cfg = settings.model_copy(update={"http_max_retries": 1})
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = OpenMeteoClient(fail_cfg, http_client=http_client)
        with pytest.raises(UpstreamServiceError):
            await client.fetch_air_quality(28.61, 77.21, "Delhi")
