"""Shared pytest fixtures for Smog-Day Planner test suite."""

import httpx
import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_app_settings, get_aqi_client
from core.config import Settings
from main import create_app
from services.aqi_client import OpenMeteoClient
from services.constants import CommuteMode, CookingFuel, HomeType, HouseholdMember, Language
from services.models import AirQualityData, HourlyPoint, UserProfile


def build_mock_aqi_client(settings: Settings) -> OpenMeteoClient:
    """Build an OpenMeteoClient backed by deterministic mocked HTTP responses."""
    hourly_times = [f"2026-11-27T{h:02d}:00" for h in range(24)]

    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api" in str(request.url):
            name = request.url.params.get("name", "")
            if name.lower() == "unknowncity":
                return httpx.Response(200, json={"results": []})
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Delhi",
                            "country": "India",
                            "latitude": 28.65,
                            "longitude": 77.23,
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "timezone": "Asia/Kolkata",
                "current": {
                    "time": "2026-11-27T08:00",
                    "us_aqi": 185,
                    "pm2_5": 98.0,
                    "pm10": 150.0,
                    "nitrogen_dioxide": 41.0,
                },
                "hourly": {
                    "time": hourly_times,
                    "us_aqi": [210 - (h * 4 if 6 <= h <= 15 else 0) for h in range(24)],
                    "pm2_5": [90.0 for _ in range(24)],
                    "pm10": [140.0 for _ in range(24)],
                    "nitrogen_dioxide": [38.0 for _ in range(24)],
                },
            },
        )

    async_http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return OpenMeteoClient(settings, http_client=async_http)


@pytest.fixture
def settings() -> Settings:
    """Default test settings with no Gemini API key (deterministic fallback mode)."""
    return Settings(gemini_api_key=None)


@pytest.fixture
def sample_profile() -> UserProfile:
    """Standard validated user profile fixture."""
    return UserProfile(
        household=[HouseholdMember.KIDS],
        commute_mode=CommuteMode.CAR,
        cooking_fuel=CookingFuel.LPG,
        has_air_purifier=True,
        home_type=HomeType.APARTMENT_SEALED,
        language=Language.EN,
        routine_note="Morning school run at 8am",
    )


@pytest.fixture
def sample_air_quality() -> AirQualityData:
    """Normalized AirQualityData fixture with 24 hourly forecast points."""
    hourly = [
        HourlyPoint(
            time=f"2026-11-27T{hour:02d}:00",
            hour=hour,
            us_aqi=float(240 - (hour * 5) if 6 <= hour <= 15 else 220),
            pm2_5=110.0,
            pm10=160.0,
            nitrogen_dioxide=45.0,
        )
        for hour in range(24)
    ]
    return AirQualityData(
        location_name="Delhi",
        country="India",
        latitude=28.65,
        longitude=77.23,
        timezone="Asia/Kolkata",
        fetched_at_utc="2026-11-27T10:00:00+00:00",
        current_us_aqi=180.0,
        current_pm2_5=90.0,
        current_pm10=140.0,
        current_no2=40.0,
        hourly=hourly,
    )


@pytest.fixture
def fake_aqi_client(settings: Settings) -> OpenMeteoClient:
    """Mocked OpenMeteoClient using deterministic MockTransport."""
    return build_mock_aqi_client(settings)


@pytest.fixture
def api_client(settings: Settings, fake_aqi_client: OpenMeteoClient) -> TestClient:
    """FastAPI TestClient configured with dependency overrides."""
    app = create_app(settings=settings)
    app.dependency_overrides[get_app_settings] = lambda: settings
    app.dependency_overrides[get_aqi_client] = lambda: fake_aqi_client
    return TestClient(app)
