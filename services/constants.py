"""Shared domain vocabularies, StrEnums, frozen sets, and threshold constants."""

from enum import StrEnum


class HouseholdMember(StrEnum):
    """Household vulnerability flags that escalate health guidance."""

    KIDS = "kids"
    ELDERLY = "elderly"
    ASTHMA = "asthma"


class CommuteMode(StrEnum):
    """Supported primary daily commute options."""

    CAR = "car"
    TWO_WHEELER = "two_wheeler"
    BUS_METRO = "bus_metro"
    WALK_CYCLE = "walk_cycle"
    WFH = "wfh"


class CookingFuel(StrEnum):
    """Supported primary household cooking fuels."""

    LPG = "lpg"
    ELECTRIC_INDUCTION = "electric_induction"
    PNG = "png"
    BIOMASS_WOOD = "biomass_wood"
    KEROSENE = "kerosene"


class HomeType(StrEnum):
    """Residential building types affecting indoor air infiltration."""

    APARTMENT_SEALED = "apartment_sealed"
    OLDER_DRAFTY = "older_drafty"
    INDEPENDENT_HOUSE = "independent_house"
    GROUND_FLOOR_ROADSIDE = "ground_floor_roadside"


class Language(StrEnum):
    """Supported user interface and advice output languages."""

    EN = "en"
    HI = "hi"


class RiskLevel(StrEnum):
    """US EPA Air Quality Index severity tiers."""

    GOOD = "good"
    MODERATE = "moderate"
    UNHEALTHY_SENSITIVE = "unhealthy_sensitive"
    UNHEALTHY = "unhealthy"
    VERY_UNHEALTHY = "very_unhealthy"
    HAZARDOUS = "hazardous"


class AdviceSource(StrEnum):
    """Origin of generated advice content."""

    GEMINI = "gemini"
    DETERMINISTIC_FALLBACK = "deterministic_fallback"


class AdviceSection(StrEnum):
    """Top-level sections in the personalized plan."""

    DAY_PLAN = "day_plan"
    INDOOR_HACKS = "indoor_hacks"
    LOW_EMISSION_SWAPS = "low_emission_swaps"


HIGH_EMISSION_COMMUTES: frozenset[CommuteMode] = frozenset(
    {CommuteMode.CAR, CommuteMode.TWO_WHEELER}
)
SOLID_FUELS: frozenset[CookingFuel] = frozenset({CookingFuel.BIOMASS_WOOD, CookingFuel.KEROSENE})
GAS_FUELS: frozenset[CookingFuel] = frozenset({CookingFuel.LPG, CookingFuel.PNG})
HIGH_SMOG_RISK_LEVELS: frozenset[RiskLevel] = frozenset(
    {RiskLevel.UNHEALTHY, RiskLevel.VERY_UNHEALTHY, RiskLevel.HAZARDOUS}
)
DRAFTY_HOME_TYPES: frozenset[HomeType] = frozenset(
    {HomeType.OLDER_DRAFTY, HomeType.GROUND_FLOOR_ROADSIDE}
)

# Time window & forecast scanning constants (24-hour clock)
HOURS_PER_DAY = 24
DAYTIME_START_HOUR = 6
DAYTIME_END_HOUR = 20
OUTDOOR_WINDOW_HOURS = 2
DEFAULT_BEST_WINDOW_START = 13
DEFAULT_BEST_WINDOW_END = 15
DEFAULT_WORST_WINDOW_START = 7
DEFAULT_WORST_WINDOW_END = 9
SENSITIVE_AQI_THRESHOLD = 50.0
UNHEALTHY_SENSITIVE_AQI_THRESHOLD = 100.0
