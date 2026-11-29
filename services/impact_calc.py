"""Deterministic health and emissions impact calculator using documented constants."""

from services.constants import (
    GAS_FUELS,
    SENSITIVE_AQI_THRESHOLD,
    SOLID_FUELS,
    UNHEALTHY_SENSITIVE_AQI_THRESHOLD,
    AdviceSection,
    CommuteMode,
)
from services.models import ImpactEstimate, RiskAssessment, UserProfile

# Source: NIOSH 42 CFR Part 84 (minimum 95% filtration of 0.3 um test aerosols)
NIOSH_N95_FILTRATION_PCT = 95.0

# Source: Conservative community-fit adjustment below NIOSH 95% filter media rating
NIOSH_N95_FIELD_REDUCTION_PCT = 80.0

# Source: US DOE / US EPA True HEPA definition (99.97% capture at 0.3 um MPPS)
EPA_HEPA_FILTER_EFFICIENCY_PCT = 99.97

# Source: Conservative indoor PM2.5 reduction from US EPA residential HEPA cleaner guidance
EPA_HEPA_INDOOR_PM25_REDUCTION_PCT = 50.0

# Source: WHO Global Air Quality Guidelines (2021), 24-hour mean PM2.5 target
WHO_PM25_24H_GUIDELINE_UG_M3 = 15.0

# Source: UK DEFRA / DESNZ Greenhouse Gas Conversion Factors (average petrol car ~160-165 g/km)
DEFRA_PETROL_CAR_CO2_G_PER_KM = 164.0

# Source: UK DEFRA / DESNZ conversion factors (local bus ~80-105 g CO2e/passenger-km)
DEFRA_LOCAL_BUS_CO2E_G_PER_PKM = 96.0

# Source: UK DEFRA / DESNZ conversion factors (metro/light rail ~20-40 g CO2e/passenger-km)
DEFRA_METRO_RAIL_CO2E_G_PER_PKM = 29.0

# Documented modeling assumption for daily urban round-trip commute
ASSUMED_DAILY_ROUND_TRIP_KM = 10.0
_GRAMS_PER_KG = 1000.0

# Source: CCAC / Clean Cooking Alliance (~10% LPG combustion PM2.5; ~90% frying/oil)
CCAC_LPG_COMBUSTION_PM25_SHARE_PCT = 10.0

# Source: CCAC / Clean Cooking Alliance (solid biomass emits 50-100x more PM2.5/MJ than LPG)
CCAC_BIOMASS_VS_LPG_PM25_MIN_FACTOR = 50


def _build_commute_impact(profile: UserProfile) -> ImpactEstimate:
    """Calculate daily CO2e savings from low-emission transport choices."""
    mode = profile.commute_mode
    if mode == CommuteMode.CAR:
        saved_g = (
            DEFRA_PETROL_CAR_CO2_G_PER_KM - DEFRA_METRO_RAIL_CO2E_G_PER_PKM
        ) * ASSUMED_DAILY_ROUND_TRIP_KM
        value = f"~{saved_g / _GRAMS_PER_KG:.2f} kg CO2e/day avoided (10 km car -> metro)"
    elif mode == CommuteMode.TWO_WHEELER:
        saved_g = (
            DEFRA_LOCAL_BUS_CO2E_G_PER_PKM - DEFRA_METRO_RAIL_CO2E_G_PER_PKM
        ) * ASSUMED_DAILY_ROUND_TRIP_KM
        value = f"~{saved_g / _GRAMS_PER_KG:.2f} kg CO2e/day avoided + lower traffic PM2.5 intake"
    elif mode == CommuteMode.BUS_METRO:
        saved_g = (
            DEFRA_PETROL_CAR_CO2_G_PER_KM - DEFRA_METRO_RAIL_CO2E_G_PER_PKM
        ) * ASSUMED_DAILY_ROUND_TRIP_KM
        value = f"~{saved_g / _GRAMS_PER_KG:.2f} kg CO2e/day already saved vs petrol car"
    else:
        saved_g = DEFRA_PETROL_CAR_CO2_G_PER_KM * ASSUMED_DAILY_ROUND_TRIP_KM
        value = f"~{saved_g / _GRAMS_PER_KG:.2f} kg CO2e/day tailpipe emissions avoided vs car"

    return ImpactEstimate(
        id="commute_swap",
        section=AdviceSection.LOW_EMISSION_SWAPS,
        metric_label="Transport CO2e impact",
        value_text=value,
        source_citation=(
            "UK DEFRA/DESNZ conversion factors (car 164 g/km, bus 96 g/pkm, "
            "metro 29 g/pkm; 10 km round trip)"
        ),
    )


def _build_cooking_impact(profile: UserProfile) -> ImpactEstimate:
    """Calculate indoor PM2.5 impact of cleaner cooking fuel and ventilation."""
    if profile.cooking_fuel in SOLID_FUELS:
        value = (
            f"{CCAC_BIOMASS_VS_LPG_PM25_MIN_FACTOR}x+ lower stove PM2.5/MJ "
            "switching to LPG/induction"
        )
    elif profile.cooking_fuel in GAS_FUELS:
        value = (
            f"Eliminates {CCAC_LPG_COMBUSTION_PM25_SHARE_PCT:.0f}% gas PM2.5 + "
            "90% oil fume capture with exhaust"
        )
    else:
        value = "Zero fuel-combustion PM2.5; exhaust captures ~90% frying oil aerosols"

    return ImpactEstimate(
        id="cooking_swap",
        section=AdviceSection.LOW_EMISSION_SWAPS,
        metric_label="Kitchen PM2.5 reduction",
        value_text=value,
        source_citation="CCAC / Clean Cooking Alliance fuel PM2.5 evaluations",
    )


def _build_exposure_impacts(profile: UserProfile, risk: RiskAssessment) -> list[ImpactEstimate]:
    """Compute outdoor timing, mask filtration, and indoor purifier exposure impacts."""
    aqi_drop = max(
        0.0, round(risk.worst_outdoor_window.peak_aqi - risk.best_outdoor_window.avg_aqi, 1)
    )
    window_text = (
        f"-{aqi_drop:.0f} AQI points vs peak hour ({risk.pm2_5:.1f} vs "
        f"{WHO_PM25_24H_GUIDELINE_UG_M3:.0f} ug/m3 WHO 24h target)"
    )
    needs_mask = risk.aqi > UNHEALTHY_SENSITIVE_AQI_THRESHOLD or (
        risk.sensitive_household and risk.aqi > SENSITIVE_AQI_THRESHOLD
    )
    mask_text = (
        f"{NIOSH_N95_FIELD_REDUCTION_PCT:.0f}% conservative exposure drop "
        f"({NIOSH_N95_FILTRATION_PCT:.0f}% filter rating)"
        if needs_mask
        else f"Optional today; N95 blocks {NIOSH_N95_FILTRATION_PCT:.0f}% of >=0.3 um particles"
    )
    indoor_text = (
        f"~{EPA_HEPA_INDOOR_PM25_REDUCTION_PCT:.0f}%+ indoor PM2.5 drop "
        f"({EPA_HEPA_FILTER_EFFICIENCY_PCT:.2f}% HEPA media)"
        if profile.has_air_purifier
        else (
            f"Timed sealing + wet mopping; HEPA adds ~{EPA_HEPA_INDOOR_PM25_REDUCTION_PCT:.0f}% "
            "indoor PM2.5 drop"
        )
    )
    return [
        ImpactEstimate(
            id="window_timing",
            section=AdviceSection.DAY_PLAN,
            metric_label="Peak avoidance",
            value_text=window_text,
            source_citation="Open-Meteo live forecast & WHO 2021 AQG (15 ug/m3 24h PM2.5)",
        ),
        ImpactEstimate(
            id="mask_protection",
            section=AdviceSection.DAY_PLAN,
            metric_label="Mask filtration",
            value_text=mask_text,
            source_citation="NIOSH 42 CFR Part 84 N95 standard (95% at 0.3 um)",
        ),
        ImpactEstimate(
            id="indoor_air",
            section=AdviceSection.INDOOR_HACKS,
            metric_label="Indoor PM2.5 control",
            value_text=indoor_text,
            source_citation="US DOE/EPA True HEPA standard (99.97% at 0.3 um)",
        ),
    ]


def calculate_impacts(profile: UserProfile, risk: RiskAssessment) -> list[ImpactEstimate]:
    """Compute documented health and emission impacts tailored to profile and live AQI."""
    return [
        *_build_exposure_impacts(profile, risk),
        _build_commute_impact(profile),
        _build_cooking_impact(profile),
    ]
