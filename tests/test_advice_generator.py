"""Unit tests for Gemini advice generator, schema validation, and fallback."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import pydantic
import pytest
from google.genai import errors as genai_errors

from core.config import Settings
from services.advice_generator import _get_client, build_fallback_advice, generate_advice
from services.constants import AdviceSource, Language
from services.impact_calc import calculate_impacts
from services.models import AdviceItem, AdvicePlanLLM, AirQualityData, UserProfile
from services.risk_engine import assess_risk


@pytest.mark.asyncio
async def test_generate_advice_fallback_without_key_en_and_hi(
    settings: Settings,
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """Missing GEMINI_API_KEY triggers deterministic fallback in both English and Hindi."""
    aq = sample_air_quality.model_copy(update={"current_us_aqi": 220.0, "current_pm2_5": 130.0})
    risk = assess_risk(aq, sample_profile)
    impacts = calculate_impacts(sample_profile, risk)

    plan_en = await generate_advice(settings, aq, sample_profile, risk, impacts)
    assert plan_en.source == AdviceSource.DETERMINISTIC_FALLBACK
    assert plan_en.language == Language.EN
    assert len(plan_en.day_plan) == 2
    assert len(plan_en.indoor_hacks) == 2
    assert len(plan_en.low_emission_swaps) == 2

    hi_profile = sample_profile.model_copy(update={"language": Language.HI})
    plan_hi = await generate_advice(settings, aq, hi_profile, risk, impacts)
    assert plan_hi.source == AdviceSource.DETERMINISTIC_FALLBACK
    assert plan_hi.language == Language.HI
    assert "AQI" in plan_hi.summary


@pytest.mark.asyncio
async def test_generate_advice_uses_gemini_structured_output(
    monkeypatch: pytest.MonkeyPatch,
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """Valid Gemini structured JSON is parsed, sanitized, and isolated from system prompt."""
    aq = sample_air_quality.model_copy(update={"current_us_aqi": 220.0, "current_pm2_5": 130.0})
    risk = assess_risk(aq, sample_profile)
    impacts = calculate_impacts(sample_profile, risk)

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

    keyed_settings = Settings(gemini_api_key="test-fake-key-value")
    plan = await generate_advice(keyed_settings, aq, sample_profile, risk, impacts)

    assert plan.source == AdviceSource.GEMINI
    assert plan.language == Language.EN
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
async def test_generate_advice_falls_back_on_invalid_json(
    monkeypatch: pytest.MonkeyPatch,
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """Malformed JSON output triggers deterministic fallback safely."""
    risk = assess_risk(sample_air_quality, sample_profile)
    impacts = calculate_impacts(sample_profile, risk)

    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(
        return_value=SimpleNamespace(text="{not valid json")
    )
    _get_client.cache_clear()
    monkeypatch.setattr("services.advice_generator.genai.Client", lambda api_key: mock_client)

    plan = await generate_advice(
        Settings(gemini_api_key="test-fake-key-value"),
        sample_air_quality,
        sample_profile,
        risk,
        impacts,
    )
    assert plan.source == AdviceSource.DETERMINISTIC_FALLBACK
    assert len(plan.day_plan) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "exc",
    [
        genai_errors.APIError(503, {"error": {"message": "unavailable"}}),
        TimeoutError("gemini timeout"),
        pydantic.ValidationError.from_exception_data("AdvicePlanLLM", []),
        ValueError("invalid JSON value"),
        httpx.HTTPError("connection aborted"),
    ],
)
async def test_generate_advice_handles_narrowed_exceptions(
    exc: Exception,
    monkeypatch: pytest.MonkeyPatch,
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """Each narrowed failure exception produces source == deterministic_fallback."""
    risk = assess_risk(sample_air_quality, sample_profile)
    impacts = calculate_impacts(sample_profile, risk)

    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(side_effect=exc)
    _get_client.cache_clear()
    monkeypatch.setattr("services.advice_generator.genai.Client", lambda api_key: mock_client)

    plan = await generate_advice(
        Settings(gemini_api_key="test-fake-key-value"),
        sample_air_quality,
        sample_profile,
        risk,
        impacts,
    )
    assert plan.source == AdviceSource.DETERMINISTIC_FALLBACK


@pytest.mark.parametrize("lang", [Language.EN, Language.HI])
def test_fallback_advice_consistent_structure_across_languages(
    lang: Language,
    sample_air_quality: AirQualityData,
    sample_profile: UserProfile,
) -> None:
    """English and Hindi fallbacks produce identical section counts and impact badges."""
    profile = sample_profile.model_copy(update={"language": lang})
    risk = assess_risk(sample_air_quality, profile)
    impacts = calculate_impacts(profile, risk)

    plan_en = build_fallback_advice(
        sample_air_quality.location_name,
        sample_profile.model_copy(update={"language": Language.EN}),
        risk,
        impacts,
    )
    plan_target = build_fallback_advice(sample_air_quality.location_name, profile, risk, impacts)

    assert plan_target.language == lang
    assert plan_target.source == AdviceSource.DETERMINISTIC_FALLBACK
    assert len(plan_target.day_plan) == len(plan_en.day_plan) == 2
    assert len(plan_target.indoor_hacks) == len(plan_en.indoor_hacks) == 2
    assert len(plan_target.low_emission_swaps) == len(plan_en.low_emission_swaps) == 2

    for section in ("day_plan", "indoor_hacks", "low_emission_swaps"):
        target_badges = [item.impact_badge for item in getattr(plan_target, section)]
        en_badges = [item.impact_badge for item in getattr(plan_en, section)]
        assert target_badges == en_badges
