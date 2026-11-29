# Smog-Day Planner — Urban Air Quality Assistant

Live demo: https://smog-day-planner-1058287937317.asia-south1.run.app

> **Hack2skill PromptWars Challenge 6: Urban Air Quality Assistant**
> Helping families and communities navigate severe winter smog with live AQI forecasts, deterministic health rules, documented impact estimates, and grounded bilingual GenAI advice.

---

## Problem statement alignment

Smog-Day Planner directly addresses **Challenge 6 ("Urban Air Quality Assistant")** for urban families facing severe winter smog:
- **Location & lifestyle personalisation**: Accepts city search or browser geolocation alongside household sensitivity flags (`kids`, `elderly`, `asthma`), commute mode, cooking fuel, home envelope, HEPA purifier ownership, and optional daily routine notes (`en` or `hi`).
- **Low-emission daily routines**: Identifies the cleanest and peak-smog 2-hour daytime windows from live 24-hour Open-Meteo forecasts (`services/risk_engine.py`) and pairs them with tailored outdoor/mask/exercise/school guidance.
- **Indoor air quality hacks**: Delivers actionable purifier, sealing, wet-cleaning, and window-ventilation timing tips adapted to home draftiness and equipment.
- **Sustainable alternatives with clear impact explanations**: Recommends transport and clean-cooking swaps, attaching a visible **"Why it matters"** explanation and impact badge derived strictly from documented scientific constants (`services/impact_calc.py`).

---

## 1. Chosen Vertical & Persona

- **Vertical**: Urban Public Health & Household Climate Resilience
- **Primary Persona**: Multi-generational urban households in winter-smog corridors (e.g., Delhi-NCR, Lucknow, Kanpur, Lahore) managing school commutes, older adults (60+), and family members with asthma or respiratory sensitivities.
- **Core Goal**: Translate raw pollutant numbers (US AQI, PM2.5, PM10, NO2) into **clear daily timing**, **practical indoor air hacks**, and **quantified low-emission swaps** tailored to each family's commute, cooking fuel, home envelope, and air-purifier access — in **English or Hindi**.

---

## 2. Problem & Approach

During severe winter inversions, air pollution spikes sharply in early morning and late evening hours while dipping mid-afternoon. Generic AQI widgets show a single number without answering what a family should *do* today or how individual swaps reduce exposure and emissions.

**Smog-Day Planner** separates deterministic science from generative language:
1. **Live & Forecast Data (`services/aqi_client.py`)**: Fetches real-time and 24-hour hourly forecast data (`us_aqi`, `pm2_5`, `pm10`, `nitrogen_dioxide`) from the keyless Open-Meteo Air Quality & Geocoding APIs, cached in memory for 15 minutes (`900s`).
2. **Deterministic Rule Engine (`services/risk_engine.py`)**: Classifies US AQI using official US EPA 2024 breakpoints, identifies the cleanest and most polluted 2-hour daytime windows from the hourly forecast, escalates rules for sensitive household members (`kids`, `elderly`, `asthma`), and outputs concrete mask, exercise, school, ventilation, purifier, commute, and cooking rules.
3. **Documented Impact Calculator (`services/impact_calc.py`)**: Computes exposure reductions and CO2e savings strictly from named, source-cited scientific constants (WHO 2021, NIOSH, US EPA, UK DEFRA/DESNZ, CCAC).
4. **Grounded GenAI Phrasing (`services/advice_generator.py`)**: Uses Google Gemini (`gemini-3.8-flash`) with strict structured JSON output (`AdvicePlanLLM`) to phrase empathetic, personalized advice in three sections (**Day Plan**, **Indoor Air Quality Hacks**, **Low-Emission Swaps**) without ever choosing thresholds or inventing numbers. If `GEMINI_API_KEY` is absent or an API failure occurs, a deterministic bilingual fallback returns equivalent grounded advice.

---

## 3. Architecture & Logic

```text
Browser UI (static/index.html, styles.css, app.js — Semantic HTML + CSS + Vanilla JS)
   │  POST /api/v1/plan  (City or Browser GPS + Household Profile + en/hi)
   ▼
FastAPI Gateway (main.py, api/middleware.py, api/routes.py, api/schemas.py)
   ├─ Security Headers (CSP, X-Frame-Options, nosniff) + Streaming Payload Cap (16 KB) + Rate Limit (30/min)
   ├─ Input Sanitization & Prompt-Injection Defense (core/security.py)
   ▼
Service Layer (services/)
   ├─ aqi_client.py       ──► Open-Meteo Geocoding & Air Quality APIs (15-min TTL cache, async retries)
   ├─ risk_engine.py      ──► US EPA AQI classification + 24h best/worst window + deterministic rules
   ├─ impact_calc.py      ──► Documented constants (WHO, NIOSH, EPA, DEFRA/DESNZ, CCAC)
   └─ advice_generator.py ──► Cached Gemini Client + structured JSON (or deterministic bilingual fallback)
```

### Key Modules
- `core/config.py` — Centralized `pydantic-settings` configuration loaded from environment variables (`gemini_model` default = `"gemini-3.8-flash"`, `trusted_proxy_count`, CORS, timeouts).
- `core/logging.py` — Single-line JSON structured logging with automatic secret/API-key redaction.
- `core/security.py` — Allow-list validation (`sanitize_city`, `sanitize_note`), prompt-injection pattern checks, output sanitization (`sanitize_llm_text`), and `<USER_PROFILE_DATA>` payload delimiting.
- `services/models.py` — Strict Pydantic v2 domain models shared across services.
- `services/advice_generator.py` — Client caching helper (`_get_client` via `@lru_cache(maxsize=1)`) and Gemini structured output with prompt isolation and automatic fallback.
- `api/` — Request/response schemas, sliding-window IP rate limiter, streaming request body cap (`MaxBodySizeMiddleware`), security headers middleware, and REST endpoints (`/health`, `/healthz`, `/api/v1/plan`).
- `static/` — Zero-framework accessible frontend served statically by FastAPI with no inline `<script>` or `<style>` tags.

---

## 4. How It Works Step by Step

1. **Input Collection**: The user enters a city name (English or Devanagari Hindi) or clicks **Use my location** to share browser GPS coordinates, selects household vulnerabilities (`kids`, `elderly`, `asthma`), commute mode, cooking fuel, home type, air-purifier ownership, optional 140-character routine note, and language (`en` or `hi`).
2. **Validation & Security Check**: `PlanRequest` validates enums, coordinate bounds, city allow-lists, and rejects prompt-injection patterns with HTTP `422`.
3. **Live + Forecast Lookup**: `OpenMeteoClient` resolves city coordinates (if needed) and fetches current + 24-hour forecast pollutants, serving repeat nearby lookups (`0.01°` grid) from a 15-minute bounded TTL cache.
4. **Deterministic Risk & Impact Computation**: `assess_risk()` classifies AQI, scans daytime hours (`06:00–20:00`) for best/worst 2-hour windows, and builds tailored rules; `calculate_impacts()` attaches exact source-cited health and emissions figures.
5. **Grounded Advice Generation**: `generate_advice()` passes sanitized, `<USER_PROFILE_DATA>`-delimited profile fields alongside deterministic risk/impact JSON to Gemini (`response_schema=AdvicePlanLLM`), validates the returned JSON, or seamlessly serves `build_fallback_advice()` if Gemini is unavailable or unconfigured.
6. **Accessible Rendering**: The browser updates the `aria-live="polite"` results region with a multi-cue risk banner, 12-hour accessible forecast chart, 3-section advice cards with "Why it matters" impact badges, and full source citations.

---

## 5. Assumptions & Documented Constants

All health and emissions figures come from named constants in `services/risk_engine.py` and `services/impact_calc.py`:
- **US EPA 2024 PM2.5 / AQI Breakpoints**: `0–50` Good, `51–100` Moderate, `101–150` Unhealthy for Sensitive Groups, `151–200` Unhealthy, `201–300` Very Unhealthy, `301+` Hazardous.
- **WHO 2021 Global Air Quality Guidelines**: 24-hour mean PM2.5 guideline `15.0 µg/m³` (`WHO_PM25_24H_GUIDELINE_UG_M3`).
- **NIOSH 42 CFR Part 84 (N95)**: `95%` rated filtration at `0.3 µm`; conservative community-fit exposure reduction modeled at `80%` (`NIOSH_N95_FIELD_REDUCTION_PCT`).
- **US DOE / US EPA True HEPA**: `99.97%` capture at `0.3 µm`; conservative residential indoor PM2.5 reduction modeled at `50%` (`EPA_HEPA_INDOOR_PM25_REDUCTION_PCT`).
- **UK DEFRA / DESNZ Transport Factors**: Average petrol car `164 g CO2/km`, local bus `96 g CO2e/pkm`, metro/light rail `29 g CO2e/pkm`, evaluated over an explicit `10.0 km` daily urban round-trip assumption (`ASSUMED_DAILY_ROUND_TRIP_KM`).
- **CCAC / Clean Cooking Alliance**: Solid biomass stoves emit `50–100x` more PM2.5/MJ than LPG (`CCAC_BIOMASS_VS_LPG_PM25_MIN_FACTOR = 50`); during LPG cooking, ~`10%` of PM2.5 comes from gas combustion and ~`90%` from frying/oil aerosols.
- **Medical Disclaimer**: Smog-Day Planner provides informational public-health guidance, not clinical diagnosis.

---

## 6. Security

- **Input Validation & Sanitization**: Strict Pydantic schemas with enum allow-lists, length limits (`MAX_CITY_LENGTH = 80`, `MAX_NOTE_LENGTH = 140`), coordinate range checks, and regex allow-lists (`core/security.py`).
- **Prompt-Injection Defense**: User text is never concatenated into `_SYSTEM_INSTRUCTION`. City and routine notes are scanned for injection heuristics, stripped of control chars/angle brackets, and wrapped in `<USER_PROFILE_DATA>...</USER_PROFILE_DATA>` inside the user turn. Model output is validated against `AdvicePlanLLM` and sanitized via `sanitize_llm_text()`.
- **Secrets Management**: No API keys or secrets sit in code, `.env` files, Dockerfile, or logs. On Google Cloud Run, the Gemini API key is stored securely in Google Secret Manager (secret `my-api-key`) and mounted as an environment variable at runtime. The Cloud Run runtime service account has only the least-privilege role `roles/secretmanager.secretAccessor` on that one secret. Locally, the application runs fully functional in deterministic fallback mode without an API key.
- **API & Network Protections**:
  - Bounded per-IP sliding-window rate limiter (`30` requests / `60s` default, HTTP `429` + `Retry-After`). Uses connection peer IP by default (`TRUSTED_PROXY_COUNT=0` locally) and only parses `X-Forwarded-For` from the right when `TRUSTED_PROXY_COUNT > 0` (`TRUSTED_PROXY_COUNT=1` on Cloud Run so each visitor gets their own limit behind Google Front End).
  - Pure ASGI `MaxBodySizeMiddleware` enforcing a hard `16 KB` cap on actual streamed bytes read (covering both `Content-Length` and chunked `Transfer-Encoding` requests, returning HTTP `413`).
  - Strict CORS (`allow_methods=["GET", "POST"]`, explicit `ALLOWED_ORIGINS`, `allow_credentials=False`).
  - Defense-in-depth headers on all responses: `Content-Security-Policy` (`default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`.
  - No stack traces or secrets returned to clients or logged (`redact_secrets` masks API keys).
- **Supply Chain & Container**: Pinned `requirements.txt`, non-root `appuser` in `Dockerfile`, `bandit` and `pip-audit` clean.

---

## 7. Accessibility (WCAG 2.2 AA)

- Semantic landmarks (`<header>`, `<nav>`, `<main>`, `<section>`, `<footer>`) and a visible-on-focus **Skip to main content** link.
- Explicit `<label>` associations and `<fieldset>/<legend>` grouping for household checkboxes.
- Full keyboard navigation with high-contrast `:focus-visible` outlines (`3px solid #0b4f6c`) and `>= 44px` (`2.75rem`) interactive control targets.
- `aria-live="polite"` status and results regions with `aria-busy` state during fetches, plus `aria-invalid="true"` and `role="alert"` on validation/API errors.
- **Never color alone**: Every risk banner pairs distinct border styling and dark high-contrast text (`>= 4.5:1`) and input borders (`>= 4.7:1`) with an explicit text category label and icon badge (`OK`, `MOD`, `SENS`, `HIGH`, `VERY HIGH`, `HAZARD`).
- Respects `@media (prefers-reduced-motion: reduce)`, uses responsive CSS Grid with `min(..., 100%)` tracks, and supports `200%` browser zoom without horizontal overflow.
- Full English / Hindi (`en` / `hi`) UI and advice toggle updating `<html lang>`.
- Automated WCAG 2.2 AA verification via `axe-core` + `jsdom` in CI (`tests/frontend/a11y_check.mjs`).

---

## 8. Efficiency

- Async `httpx` client (`services/aqi_client.py`) with explicit connect/read timeouts (`8.0s`) and bounded retries (`2`) on transient `429`/`5xx` or transport errors.
- Cached Gemini client (`services/advice_generator.py`) via `@lru_cache(maxsize=1)` so `genai.Client` is created once per key rather than on every HTTP request.
- Bounded LRU + TTL cache (`900s` TTL, max `256` entries) keyed to `0.01°` coordinates (~1.1 km) to avoid redundant upstream API calls.
- GZip response compression (`GZipMiddleware`, `minimum_size=500`).
- Zero-framework static frontend (~28 KB combined HTML/CSS/JS) with no external CDNs, chart libraries, or font downloads.

---

## 9. Testing & Verification Results

All checks run automatically in `.github/workflows/ci.yml` on every push and pull request to `main`.

Observed local verification results:
- **Lint (`ruff check .`)**: Passed (`All checks passed!`).
- **Strict Type Check (`mypy api core services main.py tests`)**: Passed (`Success: no issues found in 22 source files`).
- **Static Security (`bandit -r api core services main.py -c pyproject.toml`)**: Passed (`0` issues across `1468` lines scanned).
- **Dependency Vulnerability Audit (`pip-audit -r requirements.txt`)**: Passed (`No known vulnerabilities found`).
- **Python Test Suite & Coverage (`pytest --cov=api --cov=core --cov=services --cov=main --cov-fail-under=95`)**: **`51 passed`**, **`96.36%` total coverage** (`96%` rounded) with HTTP (`httpx.MockTransport`) and Gemini (`AsyncMock`) mocked:
  - `tests/test_risk_engine.py`: US EPA AQI boundary values (`0`, `50`, `50.1`, `51`, `100`, `101`, `150`, `151`, `200`, `201`, `300`, `301`, `500`), sensitive household escalation, window selection.
  - `tests/test_impact_calc.py`: Documented constant calculations and citations across all commute/cooking/purifier combinations.
  - `tests/test_aqi_client.py`: Geocoding, 24h hourly slicing, TTL cache hit/expiry/eviction, transient retry, upstream failure.
  - `tests/test_security.py`: Allow-list validation, prompt-injection blocking, `<USER_PROFILE_DATA>` delimiting, log secret redaction.
  - `tests/test_advice_generator.py`: Structured Gemini output parsing, client caching test (`test_get_client_caches_instance`), system prompt isolation, fallback on missing key / invalid JSON / runtime errors in `en` and `hi`.
  - `tests/test_api.py`: `/health` and `/healthz` endpoints, `/api/v1/plan` (city & GPS), HTTP `404`/`413`/`422`/`429`/`503`, spoofed `X-Forwarded-For` rejection, `TRUSTED_PROXY_COUNT` right-hop resolution, chunked streaming 16 KB body cap, security headers, CSP compliance.
- **Frontend Unit Tests (`node --test tests/frontend/app.test.mjs`)**: **`3 passed`** (empty-location validation & `aria-invalid` focus handling, `renderPlan` risk badge/sections & Hindi toggle, API error state handling).
- **Automated WCAG 2.2 AA Audit (`tests/frontend/a11y_check.mjs` with `axe-core` + `jsdom`)**: **`0` violations** (`21` checks passed on initial form state, `25` checks passed on rendered results state).

---

## 10. Run Locally & Deploy to Google Cloud Run

### Run Locally (Python 3.12)
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
cp .env.example .env

uvicorn main:app --host 127.0.0.1 --port 8080
```
Open `http://127.0.0.1:8080` in your browser. Locally, the application runs in deterministic fallback mode without an API key.

### Run Quality & Test Suite
```bash
ruff check .
mypy api core services main.py tests
bandit -r api core services main.py -c pyproject.toml
pip-audit -r requirements.txt
pytest --cov=api --cov=core --cov=services --cov=main --cov-report=term-missing --cov-fail-under=95
node --test tests/frontend/app.test.mjs
npm install --no-save axe-core jsdom && node tests/frontend/a11y_check.mjs
```

### Deploy to Google Cloud Run
```bash
gcloud run deploy smog-day-planner \
  --source . \
  --project hack2skill-516208 \
  --region asia-south1 \
  --allow-unauthenticated \
  --port 8080 \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 3 \
  --set-env-vars "ENVIRONMENT=production,GEMINI_MODEL=gemini-3.8-flash,TRUSTED_PROXY_COUNT=1,ALLOWED_ORIGINS=https://smog-day-planner-1058287937317.asia-south1.run.app" \
  --set-secrets "GEMINI_API_KEY=my-api-key:latest"
```
*(Or test locally with Docker: `docker build -t smog-day-planner . && docker run -p 8080:8080 smog-day-planner`)*

---

## 11. GenAI Services Used & Where

- **Google Gemini (`gemini-3.8-flash` via `google-genai` Python SDK)**: Used exclusively in `services/advice_generator.py` (`generate_advice`). It runs **server-side only** using `GEMINI_API_KEY` mounted from Google Secret Manager. Enforces structured JSON output (`response_schema=AdvicePlanLLM`) grounded in the deterministic outputs of `risk_engine.py` and `impact_calc.py`. Never called from the client browser and never calculates thresholds or emissions numbers.
- **Google Secret Manager**: Stores the Gemini API key in secret `my-api-key` and mounts it into the Cloud Run container at runtime; no secrets are ever committed or exposed to clients.
- **Google Cloud Run**: Serverless container hosting running `smog-day-planner` in region `asia-south1` with `TRUSTED_PROXY_COUNT=1` and automatic HTTPS.

---

## Built with Google Antigravity

This repository was engineered using **Google Antigravity** as an AI development environment:
- **Staged Implementation**: Built incrementally across core domain services, FastAPI + WCAG 2.2 AA static UI, and security/CI/Cloud Run hardening on a single `main` branch.
- **Automated Verification**: Used Antigravity's integrated terminal and verification workflows to enforce `ruff`, strict `mypy`, `bandit`, `pip-audit`, `pytest` (`96.36%` coverage), Node.js frontend tests, and `axe-core` WCAG 2.2 AA audits before every commit.
- **Security & Grounding Review**: Iteratively audited proxy header handling (`TRUSTED_PROXY_COUNT`), streaming body caps, prompt-injection delimiters, and non-color-only UI cues.
