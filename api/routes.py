"""FastAPI route handlers for health check and Smog-Day Planner API."""

from fastapi import APIRouter, HTTPException, status

from api.dependencies import AqiClientDep, SettingsDep
from api.schemas import HealthResponse, PlanRequest, PlanResponse
from services.aqi_client import LocationNotFoundError, UpstreamServiceError
from services.planner import MissingLocationError, build_plan

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
@router.get("/healthz", response_model=HealthResponse, tags=["system"])
async def health_check(settings: SettingsDep) -> HealthResponse:
    """Return service liveness metadata."""
    return HealthResponse(status="ok", service="smog-day-planner", version=settings.app_version)


@router.post("/api/v1/plan", response_model=PlanResponse, tags=["planner"])
async def create_plan(
    payload: PlanRequest,
    aqi_client: AqiClientDep,
    settings: SettingsDep,
) -> PlanResponse:
    """Compute air quality risk, documented impacts, and personalized daily plan."""
    try:
        return await build_plan(payload, aqi_client, settings)
    except MissingLocationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="City or coordinates required.",
        ) from exc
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
