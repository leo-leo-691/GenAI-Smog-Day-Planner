"""Async Open-Meteo Geocoding and Air Quality client with TTL cache and retries."""

import asyncio
import time
from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any

import httpx

from core.config import Settings
from core.logging import get_logger
from services.constants import HOURS_PER_DAY
from services.models import AirQualityData, GeocodedLocation, HourlyPoint

logger = get_logger(__name__)

_ISO_HOUR_PREFIX_LEN = 13
_HOUR_SLICE_START = 11
_MAX_HOUR = 23
_GEO_CACHE_TTL_SECONDS = 3600
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
_RETRY_BACKOFF_SECONDS = 0.2
_COORD_CACHE_PRECISION = 2
_API_COORD_PRECISION = 4
_FORECAST_DAYS = 2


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
    hour_part = iso_time[_HOUR_SLICE_START:_ISO_HOUR_PREFIX_LEN]
    if len(iso_time) >= _ISO_HOUR_PREFIX_LEN and hour_part.isdigit():
        return min(_MAX_HOUR, max(0, int(hour_part)))
    return 0


def _find_start_index(times: list[Any], current_time: str) -> int:
    """Locate index matching current_time hour prefix, defaulting to 0."""
    if len(current_time) < _ISO_HOUR_PREFIX_LEN:
        return 0
    prefix = current_time[:_ISO_HOUR_PREFIX_LEN]
    return next((idx for idx, ts in enumerate(times) if str(ts).startswith(prefix)), 0)


def _slice_series(hourly: dict[str, Any], key: str, start: int, end: int) -> list[Any]:
    """Safely extract and slice a forecast array from the Open-Meteo payload."""
    raw = hourly.get(key)
    return list(raw)[start:end] if isinstance(raw, list) else []


def _build_hourly_points(hourly: dict[str, Any], current_time: str) -> list[HourlyPoint]:
    """Slice next 24 hourly forecast points from Open-Meteo response arrays."""
    raw_times = hourly.get("time")
    times = list(raw_times) if isinstance(raw_times, list) else []
    start_idx = _find_start_index(times, current_time)
    end_idx = start_idx + HOURS_PER_DAY

    zipped = zip(
        times[start_idx:end_idx],
        _slice_series(hourly, "us_aqi", start_idx, end_idx),
        _slice_series(hourly, "pm2_5", start_idx, end_idx),
        _slice_series(hourly, "pm10", start_idx, end_idx),
        _slice_series(hourly, "nitrogen_dioxide", start_idx, end_idx),
        strict=False,
    )
    return [
        HourlyPoint(
            time=str(ts),
            hour=_parse_hour(str(ts)),
            us_aqi=round(_safe_float(aqi), 1),
            pm2_5=round(_safe_float(pm25), 1),
            pm10=round(_safe_float(pm10), 1),
            nitrogen_dioxide=round(_safe_float(no2), 1),
        )
        for ts, aqi, pm25, pm10, no2 in zipped
    ]


class OpenMeteoClient:
    """Async client for Open-Meteo Geocoding and Air Quality APIs."""

    def __init__(
        self,
        settings: Settings,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Initialize client with settings and optional injected AsyncClient."""
        self._settings = settings
        self._http_client = http_client or httpx.AsyncClient(
            timeout=httpx.Timeout(settings.http_timeout_seconds)
        )
        self._aqi_cache: TTLCache[AirQualityData] = TTLCache(
            ttl_seconds=settings.aqi_cache_ttl_seconds,
            max_entries=settings.aqi_cache_max_entries,
        )
        self._geo_cache: TTLCache[GeocodedLocation] = TTLCache(
            ttl_seconds=_GEO_CACHE_TTL_SECONDS,
            max_entries=settings.aqi_cache_max_entries,
        )

    @property
    def http_client(self) -> httpx.AsyncClient:
        """Return the underlying async HTTP client."""
        return self._http_client

    async def aclose(self) -> None:
        """Close the underlying httpx AsyncClient if it is not already closed."""
        if not self._http_client.is_closed:
            await self._http_client.aclose()

    async def _send_request(
        self,
        url: str,
        params: dict[str, str | int | float],
        timeout: httpx.Timeout,
    ) -> dict[str, Any]:
        """Issue one HTTP GET call and validate JSON object structure."""
        response = await self._http_client.get(url, params=params, timeout=timeout)

        if response.status_code in _RETRYABLE_STATUS_CODES:
            raise UpstreamServiceError(f"Upstream returned status {response.status_code}")
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise UpstreamServiceError("Unexpected JSON payload from upstream API.")
        return data

    async def _get_json(self, url: str, params: dict[str, str | int | float]) -> dict[str, Any]:
        """Execute GET request with explicit timeout and bounded retries."""
        timeout = httpx.Timeout(self._settings.http_timeout_seconds)
        attempts = self._settings.http_max_retries + 1
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                return await self._send_request(url, params, timeout)
            except (httpx.TransportError, httpx.HTTPStatusError, UpstreamServiceError) as exc:
                last_error = exc
                if attempt < attempts - 1:
                    await asyncio.sleep(_RETRY_BACKOFF_SECONDS * (attempt + 1))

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

    @staticmethod
    def _parse_air_quality(
        payload: dict[str, Any],
        lat: float,
        lon: float,
        location_name: str,
        country: str | None,
    ) -> AirQualityData:
        """Convert Open-Meteo response JSON into normalized AirQualityData."""
        current, hourly = payload.get("current") or {}, payload.get("hourly") or {}
        return AirQualityData(
            location_name=location_name,
            country=country,
            latitude=lat,
            longitude=lon,
            timezone=str(payload.get("timezone", "UTC")),
            fetched_at_utc=datetime.now(UTC).isoformat(),
            cached=False,
            current_us_aqi=round(_safe_float(current.get("us_aqi")), 1),
            current_pm2_5=round(_safe_float(current.get("pm2_5")), 1),
            current_pm10=round(_safe_float(current.get("pm10")), 1),
            current_no2=round(_safe_float(current.get("nitrogen_dioxide")), 1),
            hourly=_build_hourly_points(hourly, str(current.get("time", ""))),
        )

    async def fetch_air_quality(
        self,
        latitude: float,
        longitude: float,
        location_name: str,
        country: str | None = None,
    ) -> AirQualityData:
        """Fetch live and 24-hour forecast air quality data with 15-min caching."""
        lat_r = round(latitude, _API_COORD_PRECISION)
        lon_r = round(longitude, _API_COORD_PRECISION)
        lat_k = round(latitude, _COORD_CACHE_PRECISION)
        lon_k = round(longitude, _COORD_CACHE_PRECISION)
        cache_key = f"{lat_k:.2f},{lon_k:.2f}"
        cached = self._aqi_cache.get(cache_key)
        if cached is not None:
            return cached.model_copy(
                update={"cached": True, "location_name": location_name, "country": country}
            )

        payload = await self._get_json(
            self._settings.aqi_api_url,
            {
                "latitude": lat_r,
                "longitude": lon_r,
                "current": "us_aqi,pm2_5,pm10,nitrogen_dioxide",
                "hourly": "us_aqi,pm2_5,pm10,nitrogen_dioxide",
                "forecast_days": _FORECAST_DAYS,
                "timezone": "auto",
            },
        )
        data = self._parse_air_quality(payload, lat_r, lon_r, location_name, country)
        self._aqi_cache.set(cache_key, data)
        return data
