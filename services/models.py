"""Shared Pydantic domain models for Smog-Day Planner."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from core.security import sanitize_note

HouseholdFlag = Literal["kids", "elderly", "asthma"]
CommuteMode = Literal["car", "two_wheeler", "bus_metro", "walk_cycle", "wfh"]
CookingFuel = Literal["lpg", "electric_induction", "png", "biomass_wood", "kerosene"]
HomeType = Literal[
    "apartment_sealed",
    "older_drafty",
    "independent_house",
    "ground_floor_roadside",
]
Language = Literal["en", "hi"]
RiskLevel = Literal[
    "good",
    "moderate",
    "unhealthy_sensitive",
    "unhealthy",
    "very_unhealthy",
    "hazardous",
]


class UserProfile(BaseModel):
    """Validated household and lifestyle profile."""

    household: list[HouseholdFlag] = Field(default_factory=list, max_length=3)
    commute_mode: CommuteMode = "bus_metro"
    cooking_fuel: CookingFuel = "lpg"
    has_air_purifier: bool = False
    home_type: HomeType = "apartment_sealed"
    language: Language = "en"
    routine_note: str = Field(default="", max_length=140)

    @field_validator("household")
    @classmethod
    def deduplicate_household(cls, value: list[HouseholdFlag]) -> list[HouseholdFlag]:
        """Deduplicate household flags while preserving order."""
        return list(dict.fromkeys(value))

    @field_validator("routine_note")
    @classmethod
    def validate_routine_note(cls, value: str) -> str:
        """Sanitize optional routine note against disallowed text."""
        return sanitize_note(value)


class GeocodedLocation(BaseModel):
    """Resolved city coordinates from Open-Meteo Geocoding."""

    name: str
    country: str | None = None
    admin1: str | None = None
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)


class HourlyPoint(BaseModel):
    """Single hourly air quality forecast point."""

    time: str
    hour: int = Field(ge=0, le=23)
    us_aqi: float = Field(ge=0.0)
    pm2_5: float = Field(ge=0.0)
    pm10: float = Field(ge=0.0)
    nitrogen_dioxide: float = Field(ge=0.0)


class AirQualityData(BaseModel):
    """Normalized live and 24-hour forecast air quality payload."""

    location_name: str
    country: str | None = None
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timezone: str
    fetched_at_utc: str
    cached: bool = False
    current_us_aqi: float = Field(ge=0.0)
    current_pm2_5: float = Field(ge=0.0)
    current_pm10: float = Field(ge=0.0)
    current_no2: float = Field(ge=0.0)
    hourly: list[HourlyPoint] = Field(default_factory=list)


class OutdoorWindow(BaseModel):
    """Recommended or peak-pollution outdoor time window."""

    start_hour: int = Field(ge=0, le=23)
    end_hour: int = Field(ge=0, le=23)
    label: str
    avg_aqi: float = Field(ge=0.0)
    peak_aqi: float = Field(ge=0.0)


class RiskAssessment(BaseModel):
    """Deterministic output of the rule engine."""

    aqi: float = Field(ge=0.0)
    pm2_5: float = Field(ge=0.0)
    pm10: float = Field(ge=0.0)
    no2: float = Field(ge=0.0)
    who_pm25_ratio: float = Field(ge=0.0)
    risk_level: RiskLevel
    risk_label_en: str
    risk_label_hi: str
    risk_icon: str
    sensitive_household: bool
    best_outdoor_window: OutdoorWindow
    worst_outdoor_window: OutdoorWindow
    mask_rule: str
    outdoor_rule: str
    exercise_rule: str
    school_rule: str
    ventilation_rule: str
    purifier_rule: str
    commute_rule: str
    cooking_rule: str


class ImpactEstimate(BaseModel):
    """Documented quantitative impact metric."""

    id: str
    section: Literal["day_plan", "indoor_hacks", "low_emission_swaps"]
    metric_label: str
    value_text: str
    source_citation: str


class AdviceItem(BaseModel):
    """Single actionable recommendation with impact explanation."""

    title: str = Field(min_length=3, max_length=120)
    action: str = Field(min_length=8, max_length=320)
    why_it_matters: str = Field(min_length=8, max_length=320)
    impact_badge: str = Field(min_length=2, max_length=100)


class AdvicePlanLLM(BaseModel):
    """Structured schema enforced on Gemini JSON output."""

    summary: str = Field(min_length=10, max_length=360)
    day_plan: list[AdviceItem] = Field(min_length=2, max_length=4)
    indoor_hacks: list[AdviceItem] = Field(min_length=2, max_length=4)
    low_emission_swaps: list[AdviceItem] = Field(min_length=2, max_length=4)


class AdvicePlan(AdvicePlanLLM):
    """Final advice response tagged with language and server-verified source."""

    language: Language
    source: Literal["gemini", "deterministic_fallback"]
