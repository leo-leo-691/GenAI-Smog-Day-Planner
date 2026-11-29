"""Unit tests for the documented health and emission impact calculator."""

from services.constants import CommuteMode, CookingFuel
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


def test_impacts_include_all_sections_and_citations(
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """Impact calculator outputs documented values and citations for all sections."""
    aq = sample_air_quality.model_copy(update={"current_us_aqi": 190.0, "current_pm2_5": 95.0})
    profile = sample_profile.model_copy(update={"cooking_fuel": CookingFuel.BIOMASS_WOOD})
    risk = assess_risk(aq, profile)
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


def test_impacts_low_aqi_and_electric_induction(
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """Low AQI and induction cooking yield accurate non-alarmist metrics."""
    aq = sample_air_quality.model_copy(update={"current_us_aqi": 35.0, "current_pm2_5": 7.5})
    profile = sample_profile.model_copy(
        update={
            "household": [],
            "commute_mode": CommuteMode.WFH,
            "cooking_fuel": CookingFuel.ELECTRIC_INDUCTION,
            "has_air_purifier": False,
        }
    )
    risk = assess_risk(aq, profile)
    impacts = {item.id: item for item in calculate_impacts(profile, risk)}

    assert "Optional today" in impacts["mask_protection"].value_text
    assert "Zero fuel-combustion" in impacts["cooking_swap"].value_text
    assert "tailpipe emissions avoided" in impacts["commute_swap"].value_text
