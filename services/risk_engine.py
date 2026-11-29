"""Deterministic air quality risk engine and rule generator."""

from services.constants import (
    DAYTIME_END_HOUR,
    DAYTIME_START_HOUR,
    DEFAULT_BEST_WINDOW_END,
    DEFAULT_BEST_WINDOW_START,
    DEFAULT_WORST_WINDOW_END,
    DEFAULT_WORST_WINDOW_START,
    DRAFTY_HOME_TYPES,
    HIGH_SMOG_RISK_LEVELS,
    HOURS_PER_DAY,
    OUTDOOR_WINDOW_HOURS,
    CommuteMode,
    CookingFuel,
    RiskLevel,
)
from services.models import AirQualityData, HourlyPoint, OutdoorWindow, RiskAssessment, UserProfile

# Source: WHO Global Air Quality Guidelines (September 2021), 24-hour mean PM2.5 target
WHO_PM25_24H_GUIDELINE_UG_M3 = 15.0

# Source: US EPA Air Quality Index (AQI) Technical Assistance Document / 2024 PM2.5 NAAQS rule
_AQI_BANDS: tuple[tuple[float, RiskLevel, str, str, str], ...] = (
    (50.0, RiskLevel.GOOD, "Good", "अच्छा", "shield-check"),
    (100.0, RiskLevel.MODERATE, "Moderate", "मध्यम", "cloud-sun"),
    (
        150.0,
        RiskLevel.UNHEALTHY_SENSITIVE,
        "Unhealthy for Sensitive Groups",
        "संवेदनशील समूहों के लिए अस्वस्थ",
        "alert-triangle",
    ),
    (200.0, RiskLevel.UNHEALTHY, "Unhealthy", "अस्वस्थ", "alert-octagon"),
    (300.0, RiskLevel.VERY_UNHEALTHY, "Very Unhealthy", "बहुत अस्वस्थ", "skull"),
)
_HAZARDOUS_META: tuple[RiskLevel, str, str, str] = (
    RiskLevel.HAZARDOUS,
    "Hazardous",
    "खतरनाक",
    "ban",
)

_STANDARD_RULES: dict[RiskLevel, tuple[str, str, str, str]] = {
    RiskLevel.GOOD: (
        "no_mask_needed",
        "normal_outdoor_activity",
        "full_outdoor_exercise",
        "normal_school_recess",
    ),
    RiskLevel.MODERATE: (
        "no_mask_needed",
        "prefer_best_window_for_sensitive",
        "normal_outdoor_exercise",
        "normal_recess_watch_asthma",
    ),
    RiskLevel.UNHEALTHY_SENSITIVE: (
        "n95_for_long_outdoors",
        "limit_prolonged_outdoor_time",
        "move_vigorous_exercise_indoors",
        "indoor_pe_for_sensitive_kids",
    ),
    RiskLevel.UNHEALTHY: (
        "n95_ffp2_all_outdoors",
        "essential_errands_in_best_window_only",
        "indoor_exercise_only",
        "cancel_outdoor_recess_and_sports",
    ),
    RiskLevel.VERY_UNHEALTHY: (
        "n95_ffp2_strict_fit_required",
        "avoid_non_essential_outdoor_exit",
        "rest_or_gentle_indoor_stretching",
        "keep_children_indoors_mask_commute",
    ),
    RiskLevel.HAZARDOUS: (
        "n95_ffp2_emergency_exit_only",
        "stay_indoors_all_day",
        "no_strenuous_exertion",
        "indoor_schooling_avoid_morning_commute",
    ),
}

_SENSITIVE_OVERRIDES: dict[RiskLevel, tuple[str, str, str, str]] = {
    RiskLevel.MODERATE: (
        "optional_n95_for_sensitive",
        "prefer_best_window_for_sensitive",
        "light_outdoor_watch_symptoms",
        "normal_recess_watch_asthma",
    ),
    RiskLevel.UNHEALTHY_SENSITIVE: (
        "n95_required_for_sensitive_recommended_all",
        "limit_prolonged_outdoor_time",
        "move_vigorous_exercise_indoors",
        "indoor_pe_for_sensitive_kids",
    ),
}

_COMMUTE_RULE_MAP: dict[CommuteMode, str] = {
    CommuteMode.CAR: "switch_to_metro_bus_or_carpool_recirculate_ac",
    CommuteMode.TWO_WHEELER: "wear_n95_under_helmet_avoid_peak_traffic_or_metro",
    CommuteMode.BUS_METRO: "keep_metro_bus_wear_n95_during_walk_segment",
    CommuteMode.WALK_CYCLE: "shift_to_transit_on_high_aqi_or_n95_best_window",
    CommuteMode.WFH: "maintain_wfh_zero_commute_exposure",
}

_COOKING_RULE_MAP: dict[CookingFuel, str] = {
    CookingFuel.BIOMASS_WOOD: "urgent_swap_to_lpg_or_electric_induction",
    CookingFuel.KEROSENE: "urgent_swap_to_lpg_or_electric_induction",
    CookingFuel.LPG: "use_exhaust_hood_lid_consider_induction",
    CookingFuel.PNG: "use_exhaust_hood_lid_consider_induction",
    CookingFuel.ELECTRIC_INDUCTION: "keep_induction_use_exhaust_for_frying_oil",
}


def classify_us_aqi(aqi: float) -> tuple[RiskLevel, str, str, str]:
    """Map US AQI value to official category metadata and accessible icon name."""
    for upper_bound, level, label_en, label_hi, icon in _AQI_BANDS:
        if aqi <= upper_bound:
            return level, label_en, label_hi, icon
    return _HAZARDOUS_META


def _format_window_label(start_hour: int, end_hour: int) -> str:
    """Format two-hour window as HH:00-HH:00."""
    return f"{start_hour:02d}:00-{end_hour:02d}:00"


def _build_window(pair: tuple[HourlyPoint, HourlyPoint]) -> OutdoorWindow:
    """Create an OutdoorWindow from two consecutive hourly forecast points."""
    end_hour = (pair[1].hour + 1) % HOURS_PER_DAY
    return OutdoorWindow(
        start_hour=pair[0].hour,
        end_hour=end_hour,
        label=_format_window_label(pair[0].hour, end_hour),
        avg_aqi=round((pair[0].us_aqi + pair[1].us_aqi) / OUTDOOR_WINDOW_HOURS, 1),
        peak_aqi=round(max(pair[0].us_aqi, pair[1].us_aqi), 1),
    )


def find_outdoor_windows(
    hourly: list[HourlyPoint],
    fallback_aqi: float,
) -> tuple[OutdoorWindow, OutdoorWindow]:
    """Deterministically find best and worst 2-hour daytime windows from forecast."""
    daytime = [pt for pt in hourly if DAYTIME_START_HOUR <= pt.hour <= DAYTIME_END_HOUR]
    candidates = daytime if len(daytime) >= OUTDOOR_WINDOW_HOURS else hourly

    if len(candidates) < OUTDOOR_WINDOW_HOURS:
        single_aqi = round(candidates[0].us_aqi if candidates else fallback_aqi, 1)
        default_best = OutdoorWindow(
            start_hour=DEFAULT_BEST_WINDOW_START,
            end_hour=DEFAULT_BEST_WINDOW_END,
            label=_format_window_label(DEFAULT_BEST_WINDOW_START, DEFAULT_BEST_WINDOW_END),
            avg_aqi=single_aqi,
            peak_aqi=single_aqi,
        )
        default_worst = OutdoorWindow(
            start_hour=DEFAULT_WORST_WINDOW_START,
            end_hour=DEFAULT_WORST_WINDOW_END,
            label=_format_window_label(DEFAULT_WORST_WINDOW_START, DEFAULT_WORST_WINDOW_END),
            avg_aqi=single_aqi,
            peak_aqi=single_aqi,
        )
        return default_best, default_worst

    pairs = [(candidates[i], candidates[i + 1]) for i in range(len(candidates) - 1)]
    best_pair = min(
        pairs, key=lambda pair: (pair[0].us_aqi + pair[1].us_aqi) / OUTDOOR_WINDOW_HOURS
    )
    worst_pair = max(pairs, key=lambda pair: max(pair[0].us_aqi, pair[1].us_aqi))
    return _build_window(best_pair), _build_window(worst_pair)


def _derive_mask_and_outdoor_rules(
    risk_level: RiskLevel,
    sensitive: bool,
) -> tuple[str, str, str, str]:
    """Compute deterministic mask, outdoor, exercise, and school rules."""
    if sensitive and risk_level in _SENSITIVE_OVERRIDES:
        return _SENSITIVE_OVERRIDES[risk_level]
    return _STANDARD_RULES[risk_level]


def _derive_indoor_and_swap_rules(
    risk_level: RiskLevel,
    profile: UserProfile,
    best_window: OutdoorWindow,
) -> tuple[str, str, str, str]:
    """Compute deterministic ventilation, purifier, commute, and cooking rules."""
    high_smog = risk_level in HIGH_SMOG_RISK_LEVELS
    if risk_level == RiskLevel.GOOD:
        ventilation = "cross_ventilate_freely"
    elif high_smog or profile.home_type in DRAFTY_HOME_TYPES:
        ventilation = f"seal_gaps_brief_vent_only_if_safe_{best_window.label}"
    else:
        ventilation = f"ventilate_only_during_{best_window.label}"

    if profile.has_air_purifier:
        purifier = "run_hepa_continuous_sleep_mode" if high_smog else "run_hepa_during_peak_hours"
    else:
        purifier = "wet_mop_seal_drafts_consider_hepa_cadr"

    return (
        ventilation,
        purifier,
        _COMMUTE_RULE_MAP[profile.commute_mode],
        _COOKING_RULE_MAP[profile.cooking_fuel],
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
