"""End-to-end orchestration service for generating a personalized smog-day plan."""

from api.schemas import PlanRequest, PlanResponse
from core.config import Settings
from core.logging import get_logger
from services.advice_generator import generate_advice
from services.aqi_client import OpenMeteoClient
from services.impact_calc import calculate_impacts
from services.models import AirQualityData
from services.risk_engine import assess_risk

logger = get_logger(__name__)


class MissingLocationError(ValueError):
    """Raised when neither a city name nor coordinate pair is supplied."""


async def _fetch_location_air_quality(
    request: PlanRequest,
    client: OpenMeteoClient,
) -> AirQualityData:
    """Resolve city or GPS coordinates and fetch current + forecast AQI."""
    if request.latitude is not None and request.longitude is not None:
        lat, lon = request.latitude, request.longitude
        label = request.city or f"Coordinates ({lat:.2f}, {lon:.2f})"
        return await client.fetch_air_quality(lat, lon, label, None)

    if request.city is None:
        raise MissingLocationError("City or coordinates required.")

    geo = await client.resolve_city(request.city)
    return await client.fetch_air_quality(geo.latitude, geo.longitude, geo.name, geo.country)


async def build_plan(
    request: PlanRequest,
    client: OpenMeteoClient,
    settings: Settings,
) -> PlanResponse:
    """Orchestrate air quality lookup, deterministic risk assessment, impacts, and GenAI advice."""
    profile = request.to_profile()
    air_quality = await _fetch_location_air_quality(request, client)
    risk = assess_risk(air_quality, profile)
    impacts = calculate_impacts(profile, risk)
    advice = await generate_advice(settings, air_quality, profile, risk, impacts)

    logger.info(
        "Generated plan risk=%s source=%s lang=%s cached=%s",
        risk.risk_level,
        advice.source,
        advice.language,
        air_quality.cached,
    )
    return PlanResponse(
        air_quality=air_quality,
        risk=risk,
        impacts=impacts,
        advice=advice,
    )
