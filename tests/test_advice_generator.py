"""Unit tests for Gemini advice generator, schema validation, and fallback."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from core.config import Settings
from services.advice_generator import _get_client, build_fallback_advice, generate_advice
from services.constants import AdviceSource, Language
from services.impact_calc import calculate_impacts
from services.models import AdviceItem, AdvicePlanLLM, AirQualityData, UserProfile
from services.risk_engine import assess_risk


def _context() -> tuple[AirQualityData, UserProfile]:
    aq = AirQualityData(
        location_name="Delhi",
        country="India",
        latitude=28.65,
        longitude=77.23,
        timezone="Asia/Kolkata",
        fetched_at_utc="2026-11-27T10:00:00+00:00",
        current_us_aqi=220.0,
        current_pm2_5=130.0,
        current_pm10=200.0,
        current_no2=48.0,
        hourly=[],
    )
    profile = UserProfile(
        household=["kids"],
        commute_mode="car",
        cooking_fuel="lpg",
        has_air_purifier=True,
        home_type="apartment_sealed",
        language="en",
        routine_note="Morning school run at 8am",
    )
    return aq, profile


@pytest.mark.asyncio
async def test_generate_advice_fallback_without_key_en_and_hi() -> None:
    """Missing GEMINI_API_KEY triggers deterministic fallback in both English and Hindi."""
    aq, profile = _context()
    risk = assess_risk(aq, profile)
    impacts = calculate_impacts(profile, risk)

    plan_en = await generate_advice(Settings(gemini_api_key=None), aq, profile, risk, impacts)
    assert plan_en.source == "deterministic_fallback"
    assert plan_en.language == "en"
    assert len(plan_en.day_plan) == 2
    assert len(plan_en.indoor_hacks) == 2
    assert len(plan_en.low_emission_swaps) == 2

    hi_profile = profile.model_copy(update={"language": "hi"})
    plan_hi = await generate_advice(Settings(gemini_api_key=None), aq, hi_profile, risk, impacts)
    assert plan_hi.source == "deterministic_fallback"
    assert plan_hi.language == "hi"
    assert "AQI" in plan_hi.summary


@pytest.mark.asyncio
async def test_generate_advice_uses_gemini_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valid Gemini structured JSON is parsed, sanitized, and isolated from system prompt."""
    aq, profile = _context()
    risk = assess_risk(aq, profile)
    impacts = calculate_impacts(profile, risk)

    llm_payload = AdvicePlanLLM(
        summary="Delhi AQI is 220 (Very Unhealthy). Keep kids indoors today.",
        day_plan=[
            AdviceItem(
                title="Errands in 13:00-15:00",
                action="Shift school pick-up errands near 13:00-15:00.",
                why_it_matters="Why it matters: avoids peak inversion hours.",
                impact_badge="-0 AQI points",
            ),
            AdviceItem(
                title="Wear N95 respirator",
                action="Use a snug N95 mask on any essential outdoor step.",
                why_it_matters="Why it matters: 80% conservative exposure drop.",
                impact_badge="80% exposure drop",
            ),
        ],
        indoor_hacks=[
            AdviceItem(
                title="Run HEPA purifier",
                action="Keep bedroom doors shut and run purifier continuously.",
                why_it_matters="Why it matters: ~50%+ indoor PM2.5 drop.",
                impact_badge="~50%+ indoor PM2.5 drop",
            ),
            AdviceItem(
                title="Seal window drafts",
                action="Keep windows closed during peak morning smog.",
                why_it_matters="Why it matters: limits outdoor particle infiltration.",
                impact_badge="Indoor sealing",
            ),
        ],
        low_emission_swaps=[
            AdviceItem(
                title="Switch car trip to metro",
                action="Take metro instead of solo petrol car for today's trip.",
                why_it_matters="Why it matters: ~1.35 kg CO2e/day avoided.",
                impact_badge="~1.35 kg CO2e/day avoided",
            ),
            AdviceItem(
                title="Ventilate kitchen while cooking",
                action="Cover pots and run exhaust hood on medium-high.",
                why_it_matters="Why it matters: eliminates 10% gas PM2.5 + oil fumes.",
                impact_badge="90% oil fume capture",
            ),
        ],
    )

    captured_kwargs: dict[str, object] = {}

    async def fake_generate_content(**kwargs: object) -> SimpleNamespace:
        captured_kwargs.update(kwargs)
        return SimpleNamespace(text=llm_payload.model_dump_json())

    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(side_effect=fake_generate_content)
    _get_client.cache_clear()
    monkeypatch.setattr("services.advice_generator.genai.Client", lambda api_key: mock_client)

    settings = Settings(gemini_api_key="test-fake-key-value")
    plan = await generate_advice(settings, aq, profile, risk, impacts)

    assert plan.source == "gemini"
    assert plan.language == "en"
    config = captured_kwargs["config"]
    system_instruction = getattr(config, "system_instruction", "")
    assert "Morning school run at 8am" not in system_instruction
    assert "Delhi" not in system_instruction
    assert "<USER_PROFILE_DATA>" in str(captured_kwargs["contents"])


def test_get_client_caches_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    """_get_client caches exactly one genai.Client per API key."""
    created: list[str] = []

    def mock_factory(api_key: str) -> MagicMock:
        created.append(api_key)
        return MagicMock()

    _get_client.cache_clear()
    monkeypatch.setattr("services.advice_generator.genai.Client", mock_factory)

    c1 = _get_client("key-a")
    c2 = _get_client("key-a")
    assert c1 is c2
    assert len(created) == 1


@pytest.mark.asyncio
async def test_generate_advice_falls_back_on_invalid_json_or_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Malformed Gemini output or runtime failure safely triggers fallback."""
    aq, profile = _context()
    risk = assess_risk(aq, profile)
    impacts = calculate_impacts(profile, risk)

    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(
        return_value=SimpleNamespace(text="{not valid json")
    )
    _get_client.cache_clear()
    monkeypatch.setattr("services.advice_generator.genai.Client", lambda api_key: mock_client)

    settings = Settings(gemini_api_key="test-fake-key-value")
    plan = await generate_advice(settings, aq, profile, risk, impacts)
    assert plan.source == "deterministic_fallback"
    assert len(plan.day_plan) == 2

    mock_client.aio.models.generate_content = AsyncMock(side_effect=RuntimeError("network down"))
    plan_err = await generate_advice(settings, aq, profile, risk, impacts)
    assert plan_err.source == AdviceSource.DETERMINISTIC_FALLBACK


@pytest.mark.parametrize("lang", [Language.EN, Language.HI])
def test_fallback_advice_consistent_structure_across_languages(lang: Language) -> None:
    """English and Hindi fallbacks produce identical section counts and impact badges."""
    aq, base_profile = _context()
    profile = base_profile.model_copy(update={"language": lang})
    risk = assess_risk(aq, profile)
    impacts = calculate_impacts(profile, risk)

    plan_en = build_fallback_advice(
        aq.location_name,
        base_profile.model_copy(update={"language": Language.EN}),
        risk,
        impacts,
    )
    plan_target = build_fallback_advice(aq.location_name, profile, risk, impacts)

    assert plan_target.language == lang
    assert plan_target.source == AdviceSource.DETERMINISTIC_FALLBACK
    assert len(plan_target.day_plan) == len(plan_en.day_plan) == 2
    assert len(plan_target.indoor_hacks) == len(plan_en.indoor_hacks) == 2
    assert len(plan_target.low_emission_swaps) == len(plan_en.low_emission_swaps) == 2

    for section in ("day_plan", "indoor_hacks", "low_emission_swaps"):
        target_badges = [item.impact_badge for item in getattr(plan_target, section)]
        en_badges = [item.impact_badge for item in getattr(plan_en, section)]
        assert target_badges == en_badges
