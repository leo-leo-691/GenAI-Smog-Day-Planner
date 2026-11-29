"""Unit tests for the planner orchestration service."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from api.schemas import PlanRequest
from core.config import Settings
from services.constants import AdviceSource, CommuteMode, CookingFuel, HouseholdMember
from services.models import AirQualityData, GeocodedLocation, HourlyPoint
from services.planner import MissingLocationError, build_plan


def _sample_air_quality() -> AirQualityData:
    """Create sample AirQualityData for mocked planner unit tests."""
    return AirQualityData(
        location_name="Delhi",
        country="India",
        latitude=28.65,
        longitude=77.23,
        timezone="Asia/Kolkata",
        fetched_at_utc="2026-11-29T10:00:00+00:00",
        cached=False,
        current_us_aqi=195.0,
        current_pm2_5=115.0,
        current_pm10=165.0,
        current_no2=42.0,
        hourly=[
            HourlyPoint(
                time="2026-11-29T08:00",
                hour=8,
                us_aqi=220.0,
                pm2_5=135.0,
                pm10=180.0,
                nitrogen_dioxide=50.0,
            ),
            HourlyPoint(
                time="2026-11-29T14:00",
                hour=14,
                us_aqi=145.0,
                pm2_5=72.0,
                pm10=110.0,
                nitrogen_dioxide=28.0,
            ),
            HourlyPoint(
                time="2026-11-29T15:00",
                hour=15,
                us_aqi=140.0,
                pm2_5=68.0,
                pm10=105.0,
                nitrogen_dioxide=25.0,
            ),
        ],
    )


@pytest.mark.asyncio
async def test_build_plan_orchestrates_city_resolution_and_services() -> None:
    """build_plan resolves city coordinates, runs risk & impacts, and builds fallback advice."""
    mock_client = MagicMock()
    mock_client.resolve_city = AsyncMock(
        return_value=GeocodedLocation(
            name="Delhi", country="India", latitude=28.65, longitude=77.23
        )
    )
    mock_client.fetch_air_quality = AsyncMock(return_value=_sample_air_quality())

    request = PlanRequest(
        city="Delhi",
        household=[HouseholdMember.KIDS],
        commute_mode=CommuteMode.CAR,
        cooking_fuel=CookingFuel.LPG,
    )
    response = await build_plan(request, mock_client, Settings(gemini_api_key=None))

    mock_client.resolve_city.assert_awaited_once_with("Delhi")
    mock_client.fetch_air_quality.assert_awaited_once_with(28.65, 77.23, "Delhi", "India")
    assert response.risk.risk_level == "unhealthy"
    assert len(response.impacts) == 5
    assert response.advice.source == AdviceSource.DETERMINISTIC_FALLBACK


@pytest.mark.asyncio
async def test_build_plan_raises_missing_location_when_unpopulated() -> None:
    """build_plan rejects requests that somehow lack both city and coordinates."""
    mock_client = MagicMock()
    unvalidated = PlanRequest.model_construct(city=None, latitude=None, longitude=None)
    with pytest.raises(MissingLocationError):
        await build_plan(unvalidated, mock_client, Settings(gemini_api_key=None))
