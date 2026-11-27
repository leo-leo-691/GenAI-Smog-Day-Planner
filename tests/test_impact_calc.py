"""Unit tests for the documented health and emission impact calculator."""

from services.impact_calc import (
    ASSUMED_DAILY_ROUND_TRIP_KM,
    DEFRA_METRO_RAIL_CO2E_G_PER_PKM,
    DEFRA_PETROL_CAR_CO2_G_PER_KM,
    EPA_HEPA_INDOOR_PM25_REDUCTION_PCT,
    NIOSH_N95_FIELD_REDUCTION_PCT,
    calculate_impacts,
)
from services.models import AirQualityData, UserProfile
from services.risk_engine import assess_risk


def _air_quality(aqi: float = 190.0, pm25: float = 95.0) -> AirQualityData:
    return AirQualityData(
        location_name="Delhi",
        country="India",
        latitude=28.65,
        longitude=77.23,
        timezone="Asia/Kolkata",
        fetched_at_utc="2026-11-27T10:00:00+00:00",
        current_us_aqi=aqi,
        current_pm2_5=pm25,
        current_pm10=150.0,
        current_no2=42.0,
        hourly=[],
    )


def test_impacts_include_all_sections_and_citations() -> None:
    """Impact calculator outputs documented values and citations for all sections."""
    profile = UserProfile(
        household=["kids"],
        commute_mode="car",
        cooking_fuel="biomass_wood",
        has_air_purifier=True,
        home_type="apartment_sealed",
    )
    risk = assess_risk(_air_quality(), profile)
    impacts = calculate_impacts(profile, risk)

    sections = {item.section for item in impacts}
    assert sections == {"day_plan", "indoor_hacks", "low_emission_swaps"}
    assert all(item.source_citation for item in impacts)

    by_id = {item.id: item for item in impacts}
    expected_kg = (
        (DEFRA_PETROL_CAR_CO2_G_PER_KM - DEFRA_METRO_RAIL_CO2E_G_PER_PKM)
        * ASSUMED_DAILY_ROUND_TRIP_KM
        / 1000
    )
    assert f"{expected_kg:.2f} kg CO2e/day" in by_id["commute_swap"].value_text
    assert "50x+" in by_id["cooking_swap"].value_text
    assert f"{NIOSH_N95_FIELD_REDUCTION_PCT:.0f}%" in by_id["mask_protection"].value_text
    assert f"{EPA_HEPA_INDOOR_PM25_REDUCTION_PCT:.0f}%" in by_id["indoor_air"].value_text


def test_impacts_low_aqi_and_electric_induction() -> None:
    """Low AQI and induction cooking yield accurate non-alarmist metrics."""
    profile = UserProfile(
        household=[],
        commute_mode="wfh",
        cooking_fuel="electric_induction",
        has_air_purifier=False,
    )
    risk = assess_risk(_air_quality(aqi=35.0, pm25=7.5), profile)
    impacts = {item.id: item for item in calculate_impacts(profile, risk)}

    assert "Optional today" in impacts["mask_protection"].value_text
    assert "Zero fuel-combustion" in impacts["cooking_swap"].value_text
    assert "tailpipe emissions avoided" in impacts["commute_swap"].value_text
