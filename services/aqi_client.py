"""Async Open-Meteo Geocoding and Air Quality client with TTL cache and retries."""

import asyncio
import time
from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any

import httpx

from core.config import Settings
from core.logging import get_logger
from services.models import AirQualityData, GeocodedLocation, HourlyPoint

logger = get_logger(__name__)


class LocationNotFoundError(Exception):
    """Raised when a requested city cannot be geocoded."""


class UpstreamServiceError(Exception):
    """Raised when an upstream weather or air-quality API fails."""


class TTLCache[T]:
    """Bounded in-memory TTL cache with LRU eviction."""

    def __init__(self, ttl_seconds: int, max_entries: int) -> None:
        """Initialize cache with positive TTL and entry cap."""
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._store: OrderedDict[str, tuple[float, T]] = OrderedDict()

    def get(self, key: str) -> T | None:
        """Return cached value if present and unexpired, else None."""
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None
        self._store.move_to_end(key)
        return value

    def set(self, key: str, value: T) -> None:
        """Insert or refresh a cache key, evicting oldest entry if full."""
        expires_at = time.monotonic() + self._ttl_seconds
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = (expires_at, value)
        while len(self._store) > self._max_entries:
            self._store.popitem(last=False)


def _safe_float(value: Any, default: float = 0.0) -> float:
    """Convert optional numeric JSON value into a non-negative float."""
    if value is None:
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.0, parsed)


def _parse_hour(iso_time: str) -> int:
    """Extract hour (0-23) from an ISO-8601 timestamp string."""
    if len(iso_time) >= 13 and iso_time[11:13].isdigit():
        return min(23, max(0, int(iso_time[11:13])))
    return 0


def _build_hourly_points(hourly: dict[str, Any], current_time: str) -> list[HourlyPoint]:
    """Slice next 24 hourly forecast points from Open-Meteo response arrays."""
    times = hourly.get("time") or []
    aqi_list = hourly.get("us_aqi") or []
    pm25_list = hourly.get("pm2_5") or []
    pm10_list = hourly.get("pm10") or []
    no2_list = hourly.get("nitrogen_dioxide") or []

    count = min(len(times), len(aqi_list), len(pm25_list), len(pm10_list), len(no2_list))
    if count == 0:
        return []

    start_idx = 0
    current_hour_prefix = current_time[:13] if len(current_time) >= 13 else ""
    if current_hour_prefix:
        for idx in range(count):
            if str(times[idx]).startswith(current_hour_prefix):
                start_idx = idx
                break

    points: list[HourlyPoint] = []
    for idx in range(start_idx, min(count, start_idx + 24)):
        ts = str(times[idx])
        points.append(
            HourlyPoint(
                time=ts,
                hour=_parse_hour(ts),
                us_aqi=round(_safe_float(aqi_list[idx]), 1),
                pm2_5=round(_safe_float(pm25_list[idx]), 1),
                pm10=round(_safe_float(pm10_list[idx]), 1),
                nitrogen_dioxide=round(_safe_float(no2_list[idx]), 1),
            )
        )
    return points


class OpenMeteoClient:
    """Async client for Open-Meteo Geocoding and Air Quality APIs."""

    def __init__(
        self,
        settings: Settings,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Initialize client with settings and optional injected AsyncClient."""
        self._settings = settings
        self._external_client = http_client
        self._aqi_cache: TTLCache[AirQualityData] = TTLCache(
            ttl_seconds=settings.aqi_cache_ttl_seconds,
            max_entries=settings.aqi_cache_max_entries,
        )
        self._geo_cache: TTLCache[GeocodedLocation] = TTLCache(
            ttl_seconds=3600,
            max_entries=settings.aqi_cache_max_entries,
        )

    async def _get_json(self, url: str, params: dict[str, str | int | float]) -> dict[str, Any]:
        """Execute GET request with explicit timeout and bounded retries."""
        timeout = httpx.Timeout(self._settings.http_timeout_seconds)
        attempts = self._settings.http_max_retries + 1
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                if self._external_client is not None:
                    response = await self._external_client.get(url, params=params, timeout=timeout)
                else:
                    async with httpx.AsyncClient(timeout=timeout) as client:
                        response = await client.get(url, params=params)
                if response.status_code in (429, 500, 502, 503, 504):
                    raise UpstreamServiceError(f"Upstream returned status {response.status_code}")
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict):
                    raise UpstreamServiceError("Unexpected JSON payload from upstream API.")
                return data
            except (httpx.TransportError, httpx.HTTPStatusError, UpstreamServiceError) as exc:
                last_error = exc
                if attempt < attempts - 1:
                    await asyncio.sleep(0.2 * (attempt + 1))

        logger.warning("Upstream API call failed after retries: %s", type(last_error).__name__)
        raise UpstreamServiceError("Air quality service is temporarily unavailable.")

    async def resolve_city(self, city: str) -> GeocodedLocation:
        """Resolve city name to latitude/longitude using Open-Meteo Geocoding."""
        cache_key = city.casefold()
        cached = self._geo_cache.get(cache_key)
        if cached is not None:
            return cached

        payload = await self._get_json(
            self._settings.geocoding_api_url,
            {"name": city, "count": 1, "language": "en", "format": "json"},
        )
        results = payload.get("results")
        if not isinstance(results, list) or not results:
            raise LocationNotFoundError(f"Could not find coordinates for '{city}'.")

        top = results[0]
        location = GeocodedLocation(
            name=str(top.get("name", city)),
            country=str(top["country"]) if top.get("country") else None,
            admin1=str(top["admin1"]) if top.get("admin1") else None,
            latitude=float(top["latitude"]),
            longitude=float(top["longitude"]),
        )
        self._geo_cache.set(cache_key, location)
        return location

    async def fetch_air_quality(
        self,
        latitude: float,
        longitude: float,
        location_name: str,
        country: str | None = None,
    ) -> AirQualityData:
        """Fetch live and 24-hour forecast air quality data with 15-min caching."""
        lat_key = round(latitude, 2)
        lon_key = round(longitude, 2)
        cache_key = f"{lat_key:.2f},{lon_key:.2f}"

        cached = self._aqi_cache.get(cache_key)
        if cached is not None:
            return cached.model_copy(
                update={"cached": True, "location_name": location_name, "country": country}
            )

        payload = await self._get_json(
            self._settings.aqi_api_url,
            {
                "latitude": round(latitude, 4),
                "longitude": round(longitude, 4),
                "current": "us_aqi,pm2_5,pm10,nitrogen_dioxide",
                "hourly": "us_aqi,pm2_5,pm10,nitrogen_dioxide",
                "forecast_days": 2,
                "timezone": "auto",
            },
        )
        current = payload.get("current") or {}
        hourly = payload.get("hourly") or {}
        current_time = str(current.get("time", ""))
        hourly_points = _build_hourly_points(hourly, current_time)

        data = AirQualityData(
            location_name=location_name,
            country=country,
            latitude=round(latitude, 4),
            longitude=round(longitude, 4),
            timezone=str(payload.get("timezone", "UTC")),
            fetched_at_utc=datetime.now(UTC).isoformat(),
            cached=False,
            current_us_aqi=round(_safe_float(current.get("us_aqi")), 1),
            current_pm2_5=round(_safe_float(current.get("pm2_5")), 1),
            current_pm10=round(_safe_float(current.get("pm10")), 1),
            current_no2=round(_safe_float(current.get("nitrogen_dioxide")), 1),
            hourly=hourly_points,
        )
        self._aqi_cache.set(cache_key, data)
        return data
