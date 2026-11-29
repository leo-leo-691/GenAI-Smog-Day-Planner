"""Unit tests for the planner orchestration service."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from api.schemas import PlanRequest
from core.config import Settings
from services.constants import AdviceSource, CommuteMode, CookingFuel, HouseholdMember
from services.models import AirQualityData, GeocodedLocation
from services.planner import MissingLocationError, build_plan


@pytest.mark.asyncio
async def test_build_plan_orchestrates_city_resolution_and_services(
    settings: Settings,
    sample_air_quality: AirQualityData,
) -> None:
    """build_plan resolves city coordinates, runs risk & impacts, and builds fallback advice."""
    aq = sample_air_quality.model_copy(update={"current_us_aqi": 195.0, "current_pm2_5": 115.0})
    mock_client = MagicMock()
    mock_client.resolve_city = AsyncMock(
        return_value=GeocodedLocation(
            name="Delhi", country="India", latitude=28.65, longitude=77.23
        )
    )
    mock_client.fetch_air_quality = AsyncMock(return_value=aq)

    request = PlanRequest(
        city="Delhi",
        household=[HouseholdMember.KIDS],
        commute_mode=CommuteMode.CAR,
        cooking_fuel=CookingFuel.LPG,
    )
    response = await build_plan(request, mock_client, settings)

    mock_client.resolve_city.assert_awaited_once_with("Delhi")
    mock_client.fetch_air_quality.assert_awaited_once_with(28.65, 77.23, "Delhi", "India")
    assert response.risk.risk_level == "unhealthy"
    assert len(response.impacts) == 5
    assert response.advice.source == AdviceSource.DETERMINISTIC_FALLBACK


@pytest.mark.asyncio
async def test_build_plan_raises_missing_location_when_unpopulated(settings: Settings) -> None:
    """build_plan rejects requests that somehow lack both city and coordinates."""
    mock_client = MagicMock()
    unvalidated = PlanRequest.model_construct(city=None, latitude=None, longitude=None)
    with pytest.raises(MissingLocationError):
        await build_plan(unvalidated, mock_client, settings)
