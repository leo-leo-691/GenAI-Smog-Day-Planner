"""Deterministic air quality risk engine and rule generator."""

from services.models import (
    AirQualityData,
    HourlyPoint,
    OutdoorWindow,
    RiskAssessment,
    RiskLevel,
    UserProfile,
)

# Source: WHO Global Air Quality Guidelines (September 2021), 24-hour mean PM2.5 target
WHO_PM25_24H_GUIDELINE_UG_M3 = 15.0

# Source: US EPA Air Quality Index (AQI) Technical Assistance Document / 2024 PM2.5 NAAQS rule
_AQI_BANDS: tuple[tuple[float, RiskLevel, str, str, str], ...] = (
    (50.0, "good", "Good", "अच्छा", "shield-check"),
    (100.0, "moderate", "Moderate", "मध्यम", "cloud-sun"),
    (
        150.0,
        "unhealthy_sensitive",
        "Unhealthy for Sensitive Groups",
        "संवेदनशील समूहों के लिए अस्वस्थ",
        "alert-triangle",
    ),
    (200.0, "unhealthy", "Unhealthy", "अस्वस्थ", "alert-octagon"),
    (300.0, "very_unhealthy", "Very Unhealthy", "बहुत अस्वस्थ", "skull"),
)
_HAZARDOUS_META: tuple[RiskLevel, str, str, str] = (
    "hazardous",
    "Hazardous",
    "खतरनाक",
    "ban",
)


def classify_us_aqi(aqi: float) -> tuple[RiskLevel, str, str, str]:
    """Map US AQI value to official category metadata and accessible icon name."""
    for upper_bound, level, label_en, label_hi, icon in _AQI_BANDS:
        if aqi <= upper_bound:
            return level, label_en, label_hi, icon
    return _HAZARDOUS_META


def _format_window_label(start_hour: int, end_hour: int) -> str:
    """Format two-hour window as HH:00-HH:00."""
    return f"{start_hour:02d}:00-{end_hour:02d}:00"


def find_outdoor_windows(
    hourly: list[HourlyPoint],
    fallback_aqi: float,
) -> tuple[OutdoorWindow, OutdoorWindow]:
    """Deterministically find best and worst 2-hour daytime windows from forecast."""
    daytime = [point for point in hourly if 6 <= point.hour <= 20]
    candidates = daytime if len(daytime) >= 2 else hourly

    if len(candidates) < 2:
        single_aqi = round(candidates[0].us_aqi if candidates else fallback_aqi, 1)
        default_best = OutdoorWindow(
            start_hour=13,
            end_hour=15,
            label=_format_window_label(13, 15),
            avg_aqi=single_aqi,
            peak_aqi=single_aqi,
        )
        default_worst = OutdoorWindow(
            start_hour=7,
            end_hour=9,
            label=_format_window_label(7, 9),
            avg_aqi=single_aqi,
            peak_aqi=single_aqi,
        )
        return default_best, default_worst

    best_pair = min(
        ((candidates[i], candidates[i + 1]) for i in range(len(candidates) - 1)),
        key=lambda pair: (pair[0].us_aqi + pair[1].us_aqi) / 2.0,
    )
    worst_pair = max(
        ((candidates[i], candidates[i + 1]) for i in range(len(candidates) - 1)),
        key=lambda pair: max(pair[0].us_aqi, pair[1].us_aqi),
    )

    best_end = (best_pair[1].hour + 1) % 24
    worst_end = (worst_pair[1].hour + 1) % 24
    best_window = OutdoorWindow(
        start_hour=best_pair[0].hour,
        end_hour=best_end,
        label=_format_window_label(best_pair[0].hour, best_end),
        avg_aqi=round((best_pair[0].us_aqi + best_pair[1].us_aqi) / 2.0, 1),
        peak_aqi=round(max(best_pair[0].us_aqi, best_pair[1].us_aqi), 1),
    )
    worst_window = OutdoorWindow(
        start_hour=worst_pair[0].hour,
        end_hour=worst_end,
        label=_format_window_label(worst_pair[0].hour, worst_end),
        avg_aqi=round((worst_pair[0].us_aqi + worst_pair[1].us_aqi) / 2.0, 1),
        peak_aqi=round(max(worst_pair[0].us_aqi, worst_pair[1].us_aqi), 1),
    )
    return best_window, worst_window


def _derive_mask_and_outdoor_rules(
    risk_level: RiskLevel,
    sensitive: bool,
) -> tuple[str, str, str, str]:
    """Compute deterministic mask, outdoor, exercise, and school rules."""
    if risk_level == "good":
        return (
            "no_mask_needed",
            "normal_outdoor_activity",
            "full_outdoor_exercise",
            "normal_school_recess",
        )
    if risk_level == "moderate":
        mask = "optional_n95_for_sensitive" if sensitive else "no_mask_needed"
        exercise = "light_outdoor_watch_symptoms" if sensitive else "normal_outdoor_exercise"
        return (mask, "prefer_best_window_for_sensitive", exercise, "normal_recess_watch_asthma")
    if risk_level == "unhealthy_sensitive":
        mask = (
            "n95_required_for_sensitive_recommended_all"
            if sensitive
            else "n95_for_long_outdoors"
        )
        return (
            mask,
            "limit_prolonged_outdoor_time",
            "move_vigorous_exercise_indoors",
            "indoor_pe_for_sensitive_kids",
        )
    if risk_level == "unhealthy":
        return (
            "n95_ffp2_all_outdoors",
            "essential_errands_in_best_window_only",
            "indoor_exercise_only",
            "cancel_outdoor_recess_and_sports",
        )
    if risk_level == "very_unhealthy":
        return (
            "n95_ffp2_strict_fit_required",
            "avoid_non_essential_outdoor_exit",
            "rest_or_gentle_indoor_stretching",
            "keep_children_indoors_mask_commute",
        )
    return (
        "n95_ffp2_emergency_exit_only",
        "stay_indoors_all_day",
        "no_strenuous_exertion",
        "indoor_schooling_avoid_morning_commute",
    )


def _derive_indoor_and_swap_rules(
    risk_level: RiskLevel,
    profile: UserProfile,
    best_window: OutdoorWindow,
) -> tuple[str, str, str, str]:
    """Compute deterministic ventilation, purifier, commute, and cooking rules."""
    high_smog = risk_level in ("unhealthy", "very_unhealthy", "hazardous")
    if risk_level == "good":
        ventilation = "cross_ventilate_freely"
    elif high_smog or profile.home_type in ("older_drafty", "ground_floor_roadside"):
        ventilation = f"seal_gaps_brief_vent_only_if_safe_{best_window.label}"
    else:
        ventilation = f"ventilate_only_during_{best_window.label}"

    if profile.has_air_purifier:
        purifier = "run_hepa_continuous_sleep_mode" if high_smog else "run_hepa_during_peak_hours"
    else:
        purifier = "wet_mop_seal_drafts_consider_hepa_cadr"

    commute_map = {
        "car": "switch_to_metro_bus_or_carpool_recirculate_ac",
        "two_wheeler": "wear_n95_under_helmet_avoid_peak_traffic_or_metro",
        "bus_metro": "keep_metro_bus_wear_n95_during_walk_segment",
        "walk_cycle": "shift_to_transit_on_high_aqi_or_n95_best_window",
        "wfh": "maintain_wfh_zero_commute_exposure",
    }
    cooking_map = {
        "biomass_wood": "urgent_swap_to_lpg_or_electric_induction",
        "kerosene": "urgent_swap_to_lpg_or_electric_induction",
        "lpg": "use_exhaust_hood_lid_consider_induction",
        "png": "use_exhaust_hood_lid_consider_induction",
        "electric_induction": "keep_induction_use_exhaust_for_frying_oil",
    }
    return (
        ventilation,
        purifier,
        commute_map[profile.commute_mode],
        cooking_map[profile.cooking_fuel],
    )


def assess_risk(air_quality: AirQualityData, profile: UserProfile) -> RiskAssessment:
    """Convert live AQI + forecast + household profile into deterministic rules."""
    risk_level, label_en, label_hi, icon = classify_us_aqi(air_quality.current_us_aqi)
    sensitive = bool(profile.household)
    best_window, worst_window = find_outdoor_windows(
        air_quality.hourly,
        air_quality.current_us_aqi,
    )
    mask_rule, outdoor_rule, exercise_rule, school_rule = _derive_mask_and_outdoor_rules(
        risk_level,
        sensitive,
    )
    ventilation_rule, purifier_rule, commute_rule, cooking_rule = _derive_indoor_and_swap_rules(
        risk_level,
        profile,
        best_window,
    )
    who_ratio = round(air_quality.current_pm2_5 / WHO_PM25_24H_GUIDELINE_UG_M3, 1)

    return RiskAssessment(
        aqi=air_quality.current_us_aqi,
        pm2_5=air_quality.current_pm2_5,
        pm10=air_quality.current_pm10,
        no2=air_quality.current_no2,
        who_pm25_ratio=who_ratio,
        risk_level=risk_level,
        risk_label_en=label_en,
        risk_label_hi=label_hi,
        risk_icon=icon,
        sensitive_household=sensitive,
        best_outdoor_window=best_window,
        worst_outdoor_window=worst_window,
        mask_rule=mask_rule,
        outdoor_rule=outdoor_rule,
        exercise_rule=exercise_rule,
        school_rule=school_rule,
        ventilation_rule=ventilation_rule,
        purifier_rule=purifier_rule,
        commute_rule=commute_rule,
        cooking_rule=cooking_rule,
    )
