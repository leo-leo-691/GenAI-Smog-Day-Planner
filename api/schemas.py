"""API request and response Pydantic schemas."""

from pydantic import BaseModel, Field, field_validator, model_validator

from core.security import sanitize_city, sanitize_note
from services.constants import (
    CommuteMode,
    CookingFuel,
    HomeType,
    HouseholdMember,
    Language,
)
from services.models import (
    AdvicePlan,
    AirQualityData,
    ImpactEstimate,
    RiskAssessment,
    UserProfile,
)


class PlanRequest(BaseModel):
    """Validated request payload for generating a personalized smog-day plan."""

    city: str | None = Field(default=None, max_length=80)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    household: list[HouseholdMember] = Field(default_factory=list, max_length=3)
    commute_mode: CommuteMode = CommuteMode.BUS_METRO
    cooking_fuel: CookingFuel = CookingFuel.LPG
    has_air_purifier: bool = False
    home_type: HomeType = HomeType.APARTMENT_SEALED
    language: Language = Language.EN
    routine_note: str = Field(default="", max_length=140)

    @field_validator("city")
    @classmethod
    def validate_city(cls, value: str | None) -> str | None:
        """Sanitize city input when provided."""
        if value is None or not value.strip():
            return None
        return sanitize_city(value)

    @field_validator("routine_note")
    @classmethod
    def validate_note(cls, value: str) -> str:
        """Sanitize optional routine note."""
        return sanitize_note(value)

    @model_validator(mode="after")
    def validate_location_presence(self) -> "PlanRequest":
        """Ensure either a city name or a coordinate pair is supplied."""
        has_city = self.city is not None
        has_lat = self.latitude is not None
        has_lon = self.longitude is not None
        if has_lat != has_lon:
            raise ValueError("Both latitude and longitude must be provided together.")
        if not has_city and not (has_lat and has_lon):
            raise ValueError("Provide either a city name or latitude and longitude.")
        return self

    def to_profile(self) -> UserProfile:
        """Convert flat request fields into a validated UserProfile."""
        return UserProfile(
            household=self.household,
            commute_mode=self.commute_mode,
            cooking_fuel=self.cooking_fuel,
            has_air_purifier=self.has_air_purifier,
            home_type=self.home_type,
            language=self.language,
            routine_note=self.routine_note,
        )


class PlanResponse(BaseModel):
    """Complete API response containing live AQI, deterministic rules, impacts, and advice."""

    air_quality: AirQualityData
    risk: RiskAssessment
    impacts: list[ImpactEstimate]
    advice: AdvicePlan


class HealthResponse(BaseModel):
    """Liveness health check payload."""

    status: str
    service: str
    version: str
