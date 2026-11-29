"""FastAPI route handlers for health check and Smog-Day Planner API."""

from fastapi import APIRouter, HTTPException, Request, status

from api.schemas import HealthResponse, PlanRequest, PlanResponse
from core.config import Settings, get_settings
from core.logging import get_logger
from services.advice_generator import generate_advice
from services.aqi_client import LocationNotFoundError, OpenMeteoClient, UpstreamServiceError
from services.impact_calc import calculate_impacts
from services.risk_engine import assess_risk

logger = get_logger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
@router.get("/healthz", response_model=HealthResponse, tags=["system"])
async def health_check(request: Request) -> HealthResponse:
    """Return service liveness metadata."""
    settings: Settings = getattr(request.app.state, "settings", None) or get_settings()
    return HealthResponse(status="ok", service="smog-day-planner", version=settings.app_version)


@router.post("/api/v1/plan", response_model=PlanResponse, tags=["planner"])
async def create_plan(payload: PlanRequest, request: Request) -> PlanResponse:
    """Compute air quality risk, documented impacts, and personalized daily plan."""
    aqi_client: OpenMeteoClient = request.app.state.aqi_client
    settings: Settings = request.app.state.settings
    profile = payload.to_profile()

    try:
        if payload.latitude is not None and payload.longitude is not None:
            lat = payload.latitude
            lon = payload.longitude
            label = payload.city or f"Coordinates ({lat:.2f}, {lon:.2f})"
            country = None
        else:
            if payload.city is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="City or coordinates required.",
                )
            geo = await aqi_client.resolve_city(payload.city)
            lat = geo.latitude
            lon = geo.longitude
            label = geo.name
            country = geo.country

        air_quality = await aqi_client.fetch_air_quality(lat, lon, label, country)
    except LocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="City not found. Check the spelling or use browser location.",
        ) from exc
    except UpstreamServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Live air quality service is temporarily unavailable. Please retry shortly.",
        ) from exc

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
