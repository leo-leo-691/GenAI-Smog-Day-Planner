"""Unit tests for the deterministic air quality risk engine."""

import pytest

from services.constants import RiskLevel
from services.models import AirQualityData, HourlyPoint, UserProfile
from services.risk_engine import assess_risk, classify_us_aqi, find_outdoor_windows


def _sample_air_quality(aqi: float = 180.0, pm25: float = 90.0) -> AirQualityData:
    """Create deterministic AirQualityData with 24 hourly forecast points."""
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
        current_us_aqi=aqi,
        current_pm2_5=pm25,
        current_pm10=140.0,
        current_no2=40.0,
        hourly=hourly,
    )


@pytest.mark.parametrize(
    ("aqi", "expected_level"),
    [
        (0.0, "good"),
        (50.0, "good"),
        (50.1, "moderate"),
        (51.0, "moderate"),
        (100.0, "moderate"),
        (101.0, "unhealthy_sensitive"),
        (150.0, "unhealthy_sensitive"),
        (151.0, "unhealthy"),
        (200.0, "unhealthy"),
        (201.0, "very_unhealthy"),
        (300.0, "very_unhealthy"),
        (301.0, "hazardous"),
        (500.0, "hazardous"),
    ],
)
def test_classify_us_aqi_boundaries(aqi: float, expected_level: RiskLevel) -> None:
    """Every US EPA AQI category boundary maps deterministically."""
    level, label_en, label_hi, icon = classify_us_aqi(aqi)
    assert level == expected_level
    assert label_en
    assert label_hi
    assert icon


def test_sensitive_household_escalates_moderate_rules() -> None:
    """Sensitive groups receive stricter mask and exercise guidance at moderate AQI."""
    aq = _sample_air_quality(aqi=85.0, pm25=28.0)
    general = assess_risk(aq, UserProfile(household=[]))
    sensitive = assess_risk(aq, UserProfile(household=["kids", "asthma"]))

    assert general.sensitive_household is False
    assert general.mask_rule == "no_mask_needed"
    assert sensitive.sensitive_household is True
    assert sensitive.mask_rule == "optional_n95_for_sensitive"
    assert sensitive.exercise_rule == "light_outdoor_watch_symptoms"


def test_find_outdoor_windows_selects_lowest_and_peak_daytime_pairs() -> None:
    """Best outdoor window picks lowest 2h daytime average; worst picks highest peak."""
    aq = _sample_air_quality()
    best, worst = find_outdoor_windows(aq.hourly, fallback_aqi=180.0)

    assert best.start_hour == 14
    assert best.end_hour == 16
    assert best.avg_aqi < worst.peak_aqi
    assert worst.start_hour == 15
    assert worst.peak_aqi == 220.0


def test_find_outdoor_windows_empty_hourly_fallback() -> None:
    """Empty hourly forecast falls back cleanly without crashing."""
    best, worst = find_outdoor_windows([], fallback_aqi=210.0)
    assert best.avg_aqi == 210.0
    assert worst.peak_aqi == 210.0


def test_assess_risk_profile_tailoring() -> None:
    """Purifier, home type, commute, and cooking fuel shape deterministic rules."""
    aq = _sample_air_quality(aqi=260.0, pm25=165.0)
    profile = UserProfile(
        household=["elderly"],
        commute_mode="car",
        cooking_fuel="biomass_wood",
        has_air_purifier=True,
        home_type="older_drafty",
    )
    risk = assess_risk(aq, profile)

    assert risk.risk_level == "very_unhealthy"
    assert risk.who_pm25_ratio == 11.0
    assert "hepa" in risk.purifier_rule
    assert "seal_gaps" in risk.ventilation_rule
    assert "metro" in risk.commute_rule
    assert "lpg_or_electric" in risk.cooking_rule
