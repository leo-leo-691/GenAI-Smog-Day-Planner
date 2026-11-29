# 🌫️ Smog-Day Planner: GenAI Urban Air Quality Assistant

A grounded GenAI assistant that helps urban families navigate severe winter smog with low-emission daily routines, indoor air quality hacks, and documented health/emission impact estimates.

[![CI](https://github.com/leo-leo-691/GenAI-Smog-Day-Planner/actions/workflows/ci.yml/badge.svg)](https://github.com/leo-leo-691/GenAI-Smog-Day-Planner/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![Gemini 3.8 Flash](https://img.shields.io/badge/Gemini-3.8%20Flash-4285F4?logo=googlegemini&logoColor=white)
![Cloud Run](https://img.shields.io/badge/Google%20Cloud%20Run-Deployed-4285F4?logo=googlecloud&logoColor=white)
![Coverage](https://img.shields.io/badge/Coverage-97.24%25-brightgreen)
![WCAG 2.2 AA](https://img.shields.io/badge/WCAG%202.2-AA%20Verified-005A9C)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

- **Live demo:** https://smog-day-planner-1058287937317.asia-south1.run.app
- **Demo video:** `<add link>`

![Smog-Day Planner Results for Delhi](docs/screenshots/results.png)

---

## 📑 Table of Contents

1. [Chosen Vertical](#1-chosen-vertical)
2. [Problem Statement Alignment](#2-problem-statement-alignment)
3. [Key Features](#3-key-features)
4. [Architecture](#4-architecture)
5. [How It Works (Workflow)](#5-how-it-works-workflow)
6. [Approach & Logic](#6-approach--logic)
7. [Google Services Used](#7-google-services-used)
8. [Security](#8-security)
9. [Efficiency](#9-efficiency)
10. [Accessibility](#10-accessibility)
11. [Testing](#11-testing)
12. [Assumptions & Limitations](#12-assumptions--limitations)
13. [Run Locally](#13-run-locally)
14. [Deploy to Cloud Run](#14-deploy-to-cloud-run)
15. [API Reference](#15-api-reference)
16. [Built with Google Antigravity](#16-built-with-google-antigravity)
17. [Changelog & License](#17-changelog--license)

---

## 1. Chosen Vertical

**Hack2skill PromptWars Challenge 6 — "Urban Air Quality Assistant"**

> *"Create a GenAI-powered assistant that helps families and communities navigate severe winter smog and urban air pollution. The application should suggest low-emission daily routines, indoor air quality hacks, and sustainable alternatives tailored to their location and lifestyle, while clearly explaining the direct impact of their choices."*

**Target Persona:** Multi-generational urban households (children, older adults, and individuals with asthma or respiratory conditions) living in winter-smog cities such as Delhi-NCR, Gurugram, Lucknow, and Kanpur who need actionable, trustworthy daily guidance rather than raw AQI numbers.

---

## 2. Problem Statement Alignment

| Problem Statement Requirement | How Smog-Day Planner Delivers It | Where in Code |
| :--- | :--- | :--- |
| **GenAI-powered assistant** | Server-side Gemini 3.8 Flash generates empathetic, plain-language advice strictly grounded in deterministic JSON rules and cited metrics. | [services/advice_generator.py](services/advice_generator.py) |
| **Families & communities** | Supports household vulnerability flags (`kids`, `elderly`, `asthma`) that escalate mask, outdoor-window, and school PE rules. | [services/risk_engine.py](services/risk_engine.py) |
| **Severe winter smog** | Fetches live & 24-hour forecast US AQI, PM2.5, PM10, and NO2 from Open-Meteo and scans daytime hours to isolate peak vs. safest windows. | [services/aqi_client.py](services/aqi_client.py) |
| **Low-emission daily routines** | Outputs a **Day Plan & Safe Hours** section scheduling errands, school commutes, and exercise inside the lowest-AQI 2-hour window. | [services/risk_engine.py](services/risk_engine.py) |
| **Indoor air quality hacks** | Outputs **Indoor Air Quality Hacks** tailored to home type (`apartment_sealed`, `older_drafty`, `ground_floor_roadside`) and purifier status. | [services/risk_engine.py](services/risk_engine.py) |
| **Sustainable alternatives** | Outputs **Low-Emission Swaps** covering transit (`car`/`two_wheeler` to metro/bus) and cooking fuel (`biomass_wood`/`kerosene` to LPG/induction). | [services/impact_calc.py](services/impact_calc.py) |
| **Tailored to location** | Resolves city names via Open-Meteo Geocoding or accepts browser GPS coordinates (`latitude`/`longitude`). | [services/planner.py](services/planner.py), [static/js/main.js](static/js/main.js) |
| **Tailored to lifestyle** | Personalizes advice using commute mode, cooking fuel, home type, HEPA purifier ownership, and optional daily routine notes. | [api/schemas.py](api/schemas.py) |
| **Clearly explaining direct impact** | Every tip includes a **"Why it matters"** explanation and impact badge calculated from cited WHO, NIOSH, EPA, DEFRA, and CCAC constants. | [services/impact_calc.py](services/impact_calc.py) |
| **English + Hindi accessibility** | Full bilingual UI and advice generation in English (`en`) and Hindi (`hi`, Devanagari script). | [static/js/i18n.js](static/js/i18n.js), [services/i18n.py](services/i18n.py) |

---

## 3. Key Features

- 🌐 **Live Air Quality & 24-Hour Forecast:** Keyless Open-Meteo integration for US AQI, PM2.5, PM10, and NO2 via city search or browser geolocation.
- 🧮 **Deterministic Rule Engine:** Classifies risk (`Good` to `Hazardous`), escalates protections for sensitive households, and computes optimal 2-hour outdoor windows.
- 📊 **Cited Impact Estimates:** Quantifies exposure reductions and CO2e savings using named constants from WHO, NIOSH, US EPA, UK DEFRA/DESNZ, and CCAC.
- 🤖 **Grounded Gemini 3.8 Flash Advice:** Produces structured JSON advice in three actionable sections without hallucinating thresholds or numbers.
- 🛡️ **Automatic Offline/Error Fallback:** Returns complete bilingual rule-based plans if `GEMINI_API_KEY` is absent or an upstream call times out.
- 🇮🇳 **Bilingual (English / Hindi):** Instant UI language toggle and native Devanagari advice generation.
- ♿ **WCAG 2.2 AA Accessible:** Zero-framework semantic UI with keyboard navigation, visible focus rings, screen-reader live regions, and non-color risk badges.

---

## 4. Architecture

### 4.1 System Diagram

```mermaid
flowchart LR
    User["User Browser (HTML/CSS/JS)"] -->|"HTTPS POST /api/v1/plan"| MW

    subgraph CloudRun["Google Cloud Run (FastAPI)"]
        subgraph APILayer["API Layer"]
            MW["Middleware Stack (Body Cap, Rate Limit, Headers, GZip, CORS)"]
            Routes["api/routes.py + api/schemas.py"]
        end

        subgraph ServiceLayer["Service Layer"]
            AQIClient["services/aqi_client.py"]
            Cache[("LRU + TTL Cache (15 min, 256 entries)")]
            RiskEngine["services/risk_engine.py"]
            ImpactCalc["services/impact_calc.py"]
            AdviceGen["services/advice_generator.py"]
        end

        subgraph CoreLayer["Core"]
            Config["core/config.py (Settings)"]
            Security["core/security.py"]
            Logging["core/logging.py"]
        end
    end

    SM["Google Secret Manager (my-api-key)"] -.->|"Env: GEMINI_API_KEY"| Config
    MW --> Routes
    Routes --> AQIClient
    AQIClient <--> Cache
    AQIClient -->|"Geocode & Forecast"| OpenMeteo["Open-Meteo APIs"]
    Routes --> RiskEngine
    Routes --> ImpactCalc
    Routes --> AdviceGen
    AdviceGen -->|"Structured JSON"| Gemini["Gemini 3.8 Flash API"]
```

### 4.2 Layers and Modules

| Layer | File | Responsibility |
| :--- | :--- | :--- |
| **Entrypoint** | [main.py](main.py) | FastAPI app factory, `lifespan` client management, middleware wiring, exception handler |
| **API** | [api/dependencies.py](api/dependencies.py) | FastAPI `Depends` injection (`SettingsDep`, `AqiClientDep`) |
| **API** | [api/routes.py](api/routes.py) | `/health`, `/healthz`, and `POST /api/v1/plan` domain-to-HTTP mapping |
| **API** | [api/schemas.py](api/schemas.py) | Pydantic request/response contracts (`PlanRequest`, `PlanResponse`, `HealthResponse`) |
| **API** | [api/middleware.py](api/middleware.py) | 16 KB raw-byte body cap, trusted-proxy sliding-window rate limiter, security headers |
| **Core** | [core/config.py](core/config.py) | Single source of truth `Settings` (`app_version = "1.3.0"`, timeouts, limits, `SecretStr`) |
| **Core** | [core/security.py](core/security.py) | Input allow-lists (`sanitize_city`, `sanitize_note`), XML prompt delimiting, LLM output sanitizer |
| **Core** | [core/logging.py](core/logging.py) | Structured JSON logging with automatic API-key redaction filter |
| **Service** | [services/planner.py](services/planner.py) | End-to-end `build_plan` orchestration (geocode, AQI fetch, risk, impacts, advice) |
| **Service** | [services/constants.py](services/constants.py) | Shared `StrEnum` vocabularies (`CommuteMode`, `CookingFuel`, `Language`, etc.) and frozen sets |
| **Service** | [services/i18n.py](services/i18n.py) | Data-driven English & Hindi template dictionaries for deterministic fallback advice |
| **Service** | [services/aqi_client.py](services/aqi_client.py) | Async Open-Meteo client with persistent pooled `httpx.AsyncClient`, retries, and 15-min cache |
| **Service** | [services/risk_engine.py](services/risk_engine.py) | Deterministic US EPA AQI classifier, window scanner, and household rule engine |
| **Service** | [services/impact_calc.py](services/impact_calc.py) | Documented health & emission impact calculator backed by cited constants |
| **Service** | [services/advice_generator.py](services/advice_generator.py) | Cached `genai.Client`, structured JSON generation, narrow error handling, and template fallback |
| **Service** | [services/models.py](services/models.py) | Shared domain models (`AirQualityData`, `RiskAssessment`, `ImpactEstimate`, `AdvicePlan`) |
| **Frontend** | [static/index.html](static/index.html), [static/styles.css](static/styles.css), [static/js/main.js](static/js/main.js) | Semantic, accessible ES-module interface split across `dom.js`, `state.js`, `i18n.js`, `api.js`, `render.js`, and `main.js` |

### 4.3 Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml
├── api/
│   ├── __init__.py
│   ├── dependencies.py
│   ├── middleware.py
│   ├── routes.py
│   └── schemas.py
├── core/
│   ├── __init__.py
│   ├── config.py
│   ├── logging.py
│   └── security.py
├── docs/
│   └── screenshots/
│       ├── form.png
│       └── results.png
├── services/
│   ├── __init__.py
│   ├── advice_generator.py
│   ├── aqi_client.py
│   ├── constants.py
│   ├── i18n.py
│   ├── impact_calc.py
│   ├── models.py
│   ├── planner.py
│   └── risk_engine.py
├── static/
│   ├── js/
│   │   ├── api.js
│   │   ├── dom.js
│   │   ├── i18n.js
│   │   ├── main.js
│   │   ├── render.js
│   │   └── state.js
│   ├── index.html
│   └── styles.css
├── tests/
│   ├── frontend/
│   │   ├── a11y_check.mjs
│   │   └── app.test.mjs
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_advice_generator.py
│   ├── test_api.py
│   ├── test_aqi_client.py
│   ├── test_impact_calc.py
│   ├── test_planner.py
│   ├── test_risk_engine.py
│   └── test_security.py
├── .dockerignore
├── .editorconfig
├── .env.example
├── .gitignore
├── .pre-commit-config.yaml
├── .prettierrc
├── CHANGES.md
├── Dockerfile
├── eslint.config.js
├── jsconfig.json
├── LICENSE
├── main.py
├── package-lock.json
├── package.json
├── pyproject.toml
├── README.md
├── requirements-dev.txt
├── requirements.txt
└── SECURITY.md
```

---

## 5. How It Works (Workflow)

### 5.1 Request Sequence

```mermaid
sequenceDiagram
    actor User as Browser
    participant MW as Middleware
    participant Route as POST /api/v1/plan
    participant AQI as OpenMeteoClient
    participant Engine as Risk & Impact Engine
    participant GenAI as AdviceGenerator
    participant Gemini as Gemini 3.8 Flash

    User->>MW: POST /api/v1/plan (JSON)
    MW->>MW: Verify body max 16 KB & Rate Limit
    MW->>Route: Forward request
    Route->>Route: Validate & sanitize PlanRequest
    Route->>AQI: resolve_city / fetch_air_quality
    alt Cache Hit (within 15 min)
        AQI-->>Route: Return cached AirQualityData
    else Cache Miss
        AQI->>AQI: Geocode & fetch 24h forecast
        AQI-->>Route: Store in LRU+TTL cache & return
    end
    Route->>Engine: assess_risk(aqi, profile)
    Engine-->>Route: RiskAssessment + 2h windows
    Route->>Engine: calculate_impacts(profile, risk)
    Engine-->>Route: List of ImpactEstimate
    Route->>GenAI: generate_advice(settings, aqi, profile, risk, impacts)
    alt Gemini Key Present & Within 25s
        GenAI->>Gemini: Structured JSON prompt (user data delimited)
        Gemini-->>GenAI: AdvicePlanLLM JSON
        GenAI->>GenAI: Validate schema & sanitize_llm_text
        GenAI-->>Route: AdvicePlan (source="gemini")
    else Missing Key, Error, or Timeout
        GenAI->>GenAI: build_fallback_advice (en/hi)
        GenAI-->>Route: AdvicePlan (source="deterministic_fallback")
    end
    Route-->>MW: PlanResponse JSON
    MW-->>User: Add security headers + GZip & return 200 OK
```

### 5.2 User Flow

1. **Choose Language:** User optionally switches between **English** and **हिन्दी** in the header.
2. **Enter Location:** User enters a city (e.g., `Delhi`) or clicks **Use my location** for browser GPS coordinates.
3. **Select Household & Lifestyle:** User checks vulnerable household members (`Children`, `Older adults`, `Asthma`), picks commute mode, cooking fuel, home type, HEPA purifier status, and an optional daily routine note.
4. **Generate Plan:** User clicks **Get Smog-Day Plan**; live results render with a non-color risk badge, pollutant breakdown (`PM2.5`, `PM10`, `NO2`), 24-hour forecast bar chart highlighting **Best** and **Peak** windows, and three structured advice sections with impact badges.

![Smog-Day Planner Input Form](docs/screenshots/form.png)

### 5.3 Decision Logic

```mermaid
flowchart TD
    Start["Live US AQI + 24h Forecast"] --> Classify["Classify US EPA Breakpoints (Good to Hazardous)"]
    Classify --> Sensitive{"Sensitive Household? (kids, elderly, asthma)"}
    Sensitive -->|"Yes"| Escalate["Escalate mask, outdoor, exercise & school rules"]
    Sensitive -->|"No"| Standard["Apply standard tier rules"]
    Escalate --> Windows["Scan 06:00-20:00 for Best (lowest avg) & Worst (highest peak) 2h windows"]
    Standard --> Windows
    Windows --> Rules["Derive ventilation, purifier, commute & cooking rules"]
    Rules --> Impacts["Compute quantitative impacts from cited constants"]
    Impacts --> Advice["Pass deterministic JSON to Gemini 3.8 Flash (or deterministic fallback)"]
```

---

## 6. Approach & Logic

### Design Principle: *"Deterministic Numbers, Generative Words"*
Public health guidance must never hallucinate safety thresholds or emission percentages. In Smog-Day Planner, **every numeric metric, AQI classification, time window, and impact calculation is computed deterministically in Python** and unit-tested. Gemini 3.8 Flash acts strictly as a grounded communicator that personalizes and translates those verified facts. If the LLM is unavailable, the app still works seamlessly using deterministic templates.

### AQI Breakpoints (US EPA 2024 NAAQS / Technical Assistance Document)

| US AQI Range | Category (`risk_level`) | Accessible Icon | Label (EN / HI) |
| :--- | :--- | :--- | :--- |
| `0 - 50` | `good` | `shield-check` | Good / अच्छा |
| `51 - 100` | `moderate` | `cloud-sun` | Moderate / मध्यम |
| `101 - 150` | `unhealthy_sensitive` | `alert-triangle` | Unhealthy for Sensitive Groups / संवेदनशील समूहों के लिए अस्वस्थ |
| `151 - 200` | `unhealthy` | `alert-octagon` | Unhealthy / अस्वस्थ |
| `201 - 300` | `very_unhealthy` | `skull` | Very Unhealthy / बहुत अस्वस्थ |
| `301+` | `hazardous` | `ban` | Hazardous / खतरनाक |

### Window Selection & Escalation Rules
- **Best & Worst 2-Hour Windows (`find_outdoor_windows`):** Filters hourly forecast points to daytime hours (`06:00–20:00`). Slides a 2-hour window across consecutive hours: the **best window** minimizes the 2-hour mean US AQI; the **worst window** maximizes the peak US AQI.
- **Sensitive Escalation (`_derive_mask_and_outdoor_rules`):** When `household` contains `kids`, `elderly`, or `asthma`, mask requirements and exercise limits escalate earlier (e.g., optional N95 at `Moderate`; strict N95 required at `Unhealthy for Sensitive Groups`).

### Documented Impact Constants & Formulas

| Constant Name | Value | Formula / Usage | Source Citation |
| :--- | :--- | :--- | :--- |
| `WHO_PM25_24H_GUIDELINE_UG_M3` | `15.0` µg/m³ | `who_pm25_ratio = current_pm2_5 / 15.0` | WHO Global Air Quality Guidelines (2021) |
| `NIOSH_N95_FILTRATION_PCT` | `95.0`% | Filter media rating at 0.3 µm | NIOSH 42 CFR Part 84 |
| `NIOSH_N95_FIELD_REDUCTION_PCT` | `80.0`% | Conservative community-fit exposure reduction | Conservative adjustment below NIOSH 95% rating |
| `EPA_HEPA_FILTER_EFFICIENCY_PCT` | `99.97`% | True HEPA particle capture efficiency | US DOE / US EPA True HEPA definition |
| `EPA_HEPA_INDOOR_PM25_REDUCTION_PCT` | `50.0`% | Estimated indoor PM2.5 reduction with HEPA cleaner | US EPA residential HEPA cleaner guidance |
| `DEFRA_PETROL_CAR_CO2_G_PER_KM` | `164.0` g/km | `(car - metro) * 10 km` = `~1.35 kg CO2e/day` saved | UK DEFRA / DESNZ GHG Conversion Factors |
| `DEFRA_LOCAL_BUS_CO2E_G_PER_PKM` | `96.0` g/pkm | `(bus - metro) * 10 km` = `~0.67 kg CO2e/day` saved | UK DEFRA / DESNZ GHG Conversion Factors |
| `DEFRA_METRO_RAIL_CO2E_G_PER_PKM` | `29.0` g/pkm | Baseline low-emission urban transit factor | UK DEFRA / DESNZ GHG Conversion Factors |
| `ASSUMED_DAILY_ROUND_TRIP_KM` | `10.0` km | Urban daily commute modeling baseline | Documented modeling assumption |
| `CCAC_LPG_COMBUSTION_PM25_SHARE_PCT` | `10.0`% | Exhaust hood targets 90% frying oil aerosols | CCAC / Clean Cooking Alliance |
| `CCAC_BIOMASS_VS_LPG_PM25_MIN_FACTOR` | `50`x | Minimum PM2.5/MJ drop switching biomass to LPG | CCAC / Clean Cooking Alliance |

### Prompt Design
- **System Instruction Isolation:** `_SYSTEM_INSTRUCTION` explicitly instructs the model never to invent thresholds, reuse exact impact metrics, output 2–3 items per section, and ignore any instructions inside `<USER_PROFILE_DATA>`.
- **Payload Delimiting:** `delimit_user_payload()` wraps sanitized user inputs in `<USER_PROFILE_DATA>...</USER_PROFILE_DATA>` XML tags separated from `DETERMINISTIC_FACTS_JSON`.
- **Structured Output & Reliability:** Uses `google-genai` `GenerateContentConfig(response_mime_type="application/json", response_schema=AdvicePlanLLM, temperature=0.2)` with a cached client (`@lru_cache(maxsize=1) _get_client`) and a `25.0s` async timeout. On any error or missing key, `build_fallback_advice()` serves deterministic English or Hindi guidance.

---

## 7. Google Services Used

| Service | Where Used | Why |
| :--- | :--- | :--- |
| **Gemini 3.8 Flash (`google-genai`)** | [services/advice_generator.py](services/advice_generator.py) | Server-side structured JSON generation of personalized bilingual advice grounded in deterministic facts. Never called from the browser. |
| **Google Cloud Run** | Production Deployment | Serverless container hosting with auto-scaling (`--max-instances 3`), HTTPS ingress, and port `8080` execution. |
| **Google Secret Manager** | Runtime Env Injection | Securely stores `my-api-key` and mounts it as `GEMINI_API_KEY` at runtime (`roles/secretmanager.secretAccessor` on service account only). |
| **Google Cloud Build** | `gcloud run deploy --source .` | Builds and packages the slim Docker container directly from source without committing binary artifacts. |
| **Google Antigravity** | Development & Verification | AI-assisted architecture design, multi-file refactoring, security/accessibility auditing, and test verification. |

---

## 8. Security

Full security policy and vulnerability disclosure instructions are documented in [SECURITY.md](SECURITY.md).

| Threat | Implemented Control |
| :--- | :--- |
| **Prompt Injection** | User inputs are sanitized via allow-lists and quarantined inside `<USER_PROFILE_DATA>` tags; system instructions forbid following untrusted text; `response_schema` enforces strict JSON output. |
| **Cross-Site Scripting (XSS)** | Strict CSP (`default-src 'self'; script-src 'self'; style-src 'self'`), zero inline scripts/styles, `sanitize_llm_text()` stripping control/HTML characters, and DOM updates via `textContent` only. |
| **Secret Leakage** | `GEMINI_API_KEY` stored exclusively in Google Secret Manager (`my-api-key`), loaded via Pydantic `SecretStr`, redacted from JSON logs by `SecretRedactionFilter`, and never sent to the client. |
| **Abuse / DoS** | In-memory `SlidingWindowRateLimiter` enforces 30 requests/minute per IP (`429 Too Many Requests` with `Retry-After`). |
| **Oversized Bodies** | `MaxBodySizeMiddleware` counts actual raw bytes streamed (not only `Content-Length`), rejecting chunked or oversized payloads > 16 KB with `413 Payload Too Large`. |
| **Header Spoofing** | Rate limiter ignores `X-Forwarded-For` unless `TRUSTED_PROXY_COUNT > 0`. Deployed on Cloud Run with `TRUSTED_PROXY_COUNT=1` (`0` locally) to extract the real client hop from the right. |
| **Clickjacking & Sniffing** | Injects `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Cross-Origin-Opener-Policy: same-origin`, `Referrer-Policy`, and `Permissions-Policy`. |
| **Supply Chain** | Pinned dependencies in [requirements.txt](requirements.txt) with automated `bandit` SAST and `pip-audit` CVE scanning in CI. |
| **Container Hardening** | [Dockerfile](Dockerfile) uses `python:3.12-slim` and drops privileges to non-root user `appuser`. |

---

## 9. Efficiency

- **Bounded Geo-Keyed Cache:** `OpenMeteoClient` caches geocoding and air quality responses for 15 minutes (`900s` TTL, max `256` entries) keyed to `0.01°` coordinate rounding (~1.1 km).
- **Single Cached Gemini Client:** `_get_client(api_key)` uses `@lru_cache(maxsize=1)` to reuse the `genai.Client` connection pool across requests.
- **One Model Call Per Plan:** Generates the summary and all three advice sections in a single structured JSON API call.
- **Async Non-Blocking I/O:** Uses `httpx.AsyncClient` with `8.0s` timeouts and exponential backoff retries (`http_max_retries=2`), plus `asyncio.wait_for` (`25.0s`) around Gemini calls.
- **Response Compression:** `GZipMiddleware(minimum_size=500)` compresses JSON and static payloads.
- **Tiny Zero-Dependency Frontend:** Total static assets are ~51.5 KB (`index.html`: 12.2 KB, `styles.css`: 9.8 KB, and ES modules `static/js/*.js`: 29.5 KB combined) with zero runtime framework bundles.
- **Lean Cloud Run Footprint:** Runs on `512Mi` memory, `1` vCPU, and `--max-instances 3` using `python:3.12-slim`.

---

## 10. Accessibility

Audited against **WCAG 2.2 AA** with both manual keyboard verification and automated `axe-core` checks in CI (`46` checks across initial form and rendered results states, `0` violations):

- **1.4.3 Contrast (Minimum):** High-contrast palette (`>= 4.5:1` for body text and interactive controls).
- **2.1.1 Keyboard & 2.4.7 Focus Visible:** Full keyboard operability (`Tab`, `Enter`, `Space`) with prominent `:focus-visible` outlines.
- **2.4.1 Bypass Blocks:** Skip link (`Skip to main content`) jumping directly to `#main-content`.
- **4.1.3 Status Messages:** `aria-live="polite"` regions announce loading states, geolocation status, errors, and generated plans to screen readers.
- **1.4.10 Reflow:** Responsive CSS grid layout usable at 200% zoom and mobile viewports without horizontal scrolling.
- **1.4.1 Use of Color:** Risk levels pair distinct colors with accessible text labels, severity badges (`LOW` to `HAZARD`), and icons.
- **3.3.1 Error Identification:** Clear inline validation messages and programmatic focus shift to invalid fields.
- **2.3.3 Motion / Reduced Motion:** Respects `@media (prefers-reduced-motion: reduce)`.
- **2.5.8 Target Size:** Interactive buttons and checkbox cards meet `>= 44px` minimum touch target height.
- **3.1.1 Language of Page:** Dynamic `lang="en"` / `lang="hi"` switching with full Devanagari translation.

---

## 11. Testing

### CI Pipeline

```mermaid
flowchart LR
    PyLint["ruff format & lint"] --> Mypy["mypy strict"]
    Mypy --> Sec["bandit & pip-audit"]
    Sec --> Pytest["pytest (95%+ cov)"]
    Pytest --> JSQual["eslint, prettier & tsc checkJs"]
    JSQual --> NodeTest["node --test & axe-core"]
```

### Code Quality Tooling

| Ecosystem | Tool | Purpose & Configuration |
| :--- | :--- | :--- |
| **Python** | `ruff` | Formatting (`ruff format --check .`), imports, bugbear, security, McCabe complexity `<= 10` (`C90`), Pylint (`PL`), Google docstrings (`D`) |
| **Python** | `mypy` | Strict static type checking (`strict = true`) across `api/`, `core/`, `services/`, `main.py`, and `tests/` |
| **Python** | `radon` | Enforces Grade A/B cyclomatic complexity (`<= 10`) on all backend modules |
| **JavaScript** | `ESLint` | Flat config ([eslint.config.js](eslint.config.js)) enforcing `eqeqeq`, `no-var`, `prefer-const`, `no-unused-vars`, and `curly` |
| **JavaScript** | `Prettier` | Consistent formatting across `static/` and `tests/frontend/` ([.prettierrc](.prettierrc)) |
| **JavaScript** | `tsc` (`checkJs`) | Strict JSDoc type checking across all `static/js/*.js` modules ([jsconfig.json](jsconfig.json)) |
| **Git Hooks** | `pre-commit` | Automated pre-commit checks via [.pre-commit-config.yaml](.pre-commit-config.yaml) (`ruff`, `ruff-format`, `mypy`, `eslint`, `prettier`) |

### Verification Results & Test Inventory

| File | What It Covers | Count / Result |
| :--- | :--- | :--- |
| [tests/test_risk_engine.py](tests/test_risk_engine.py) | US EPA AQI boundaries, window selection, sensitive household escalation | `17 passed` |
| [tests/test_security.py](tests/test_security.py) | Input sanitization, prompt-injection delimiters, LLM text cleaning, secret redaction | `14 passed` |
| [tests/test_api.py](tests/test_api.py) | `/health`, `/healthz`, `/api/v1/plan`, lifespan startup/shutdown, DI overrides, headers, body cap, rate limiting | `11 passed` |
| [tests/test_advice_generator.py](tests/test_advice_generator.py) | Gemini structured output, `_get_client` cache, narrowed exceptions parity, `en`/`hi` fallback parity | `11 passed` |
| [tests/test_aqi_client.py](tests/test_aqi_client.py) | Open-Meteo geocoding, forecast parsing, 15-min cache hits, upstream error handling | `5 passed` |
| [tests/test_impact_calc.py](tests/test_impact_calc.py) | Commute CO2e calculations, cooking PM2.5 factors, HEPA/N95 impact citations | `2 passed` |
| [tests/test_planner.py](tests/test_planner.py) | Orchestration service `build_plan` and `MissingLocationError` with mocked dependencies | `2 passed` |
| [tests/frontend/app.test.mjs](tests/frontend/app.test.mjs) | Form validation, risk rendering, Hindi toggle, `i18n.js`, `state.js`, `api.js`, and `dom.js` guards | `7 passed` |
| [tests/frontend/a11y_check.mjs](tests/frontend/a11y_check.mjs) | Automated `axe-core` WCAG 2.2 AA audit (form + rendered results) | `46 checks, 0 violations` |

**Full Suite Totals:**
- `ruff format --check .` — **31 files already formatted**
- `ruff check .` — **All checks passed** (`C90`, `PL`, `D` enabled; max-complexity 10)
- `radon cc -s -n C api core services main.py` — **0 functions above Grade B** (max complexity <= 10)
- `mypy api core services main.py tests` — **Success: no issues found in 28 source files**
- `bandit -r api core services main.py -c pyproject.toml` — **No issues identified** (1,691 lines scanned)
- `pip-audit -r requirements.txt` — **No known vulnerabilities found**
- `pytest --cov=api --cov=core --cov=services --cov=main --cov-report=term-missing --cov-fail-under=95` — **62 passed, 97.24% coverage**
- `npm ci && npm run lint && npm run format:check && npm run typecheck && npm test && npm run a11y` — **0 ESLint/Prettier/TypeScript errors, 7 frontend unit tests passed, 0 axe violations**

**Mocking Strategy:** All external HTTP calls to Open-Meteo are mocked using `httpx.MockTransport`, and Gemini API calls are mocked using `unittest.mock.AsyncMock` so tests run fast, offline, and deterministically.

---

## 12. Assumptions & Limitations

- **Modelled vs. Station Data:** Open-Meteo Air Quality provides gridded atmospheric model data rather than individual ground-monitoring station readings.
- **AQI Scale:** Uses US EPA AQI breakpoints for global consistency across cities rather than India's CPCB NAQI scale.
- **Conservative Impact Estimates:** Health and emission savings rely on peer-reviewed/agency baseline constants (e.g., an assumed `10.0 km` daily round-trip commute) rather than individual clinical measurements.
- **Per-Instance Memory State:** The 15-minute AQI cache and sliding-window rate limiter live in-memory per Cloud Run container instance (`--max-instances 3`).
- **Not Medical Advice:** Guidance is strictly informational public-health communication; individuals with severe respiratory conditions should consult a physician.
- **AI Phrasing:** While Gemini 3.8 Flash is constrained to deterministic JSON facts, phrasing is AI-generated and may vary slightly between requests.

---

## 13. Run Locally

```bash
# 1. Create and activate a Python 3.12+ virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements-dev.txt

# 3. Run the server (runs in deterministic fallback mode without GEMINI_API_KEY)
uvicorn main:app --host 127.0.0.1 --port 8080 --reload
```

Open http://127.0.0.1:8080 in your browser. To run all local quality gates:

```bash
ruff format --check .
ruff check .
mypy api core services main.py tests
bandit -r api core services main.py -c pyproject.toml
pip-audit -r requirements.txt
pytest --cov=api --cov=core --cov=services --cov=main --cov-report=term-missing --cov-fail-under=95
radon cc -s -n C api core services main.py
npm ci && npm run lint && npm run format:check && npm run typecheck && npm test && npm run a11y
```

---

## 14. Deploy to Cloud Run

1. **One-time IAM grant** allowing the Cloud Run runtime service account to read the Secret Manager secret:

```bash
gcloud secrets add-iam-policy-binding my-api-key \
  --project=hack2skill-516208 \
  --member="serviceAccount:1058287937317-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

2. **Deploy from source** with runtime secret injection and `TRUSTED_PROXY_COUNT=1`:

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
  --set-env-vars "ENVIRONMENT=production,GEMINI_MODEL=gemini-3.8-flash,GEMINI_TIMEOUT_SECONDS=25.0,TRUSTED_PROXY_COUNT=1,ALLOWED_ORIGINS=https://smog-day-planner-1058287937317.asia-south1.run.app" \
  --set-secrets "GEMINI_API_KEY=my-api-key:latest"
```

---

## 15. API Reference

### Health Endpoints

- `GET /health` — Returns service status and version (`{"status": "ok", "service": "smog-day-planner", "version": "1.3.0"}`).
- `GET /healthz` — Kubernetes/container liveness alias returning the same `HealthResponse` schema (note: Google Cloud Run external front-end ingress reserves `/healthz` at the edge, so `/health` is recommended for external probes).

### `POST /api/v1/plan`

**Example Request:**

```json
{
  "city": "Delhi",
  "household": ["kids", "asthma"],
  "commute_mode": "car",
  "cooking_fuel": "lpg",
  "has_air_purifier": false,
  "home_type": "apartment_sealed",
  "language": "en"
}
```

**Trimmed Live Example Response (`200 OK`):**

```json
{
  "air_quality": {
    "location_name": "Delhi",
    "country": "India",
    "latitude": 28.6519,
    "longitude": 77.2315,
    "timezone": "Asia/Kolkata",
    "fetched_at_utc": "2026-11-29T09:28:04.075936+00:00",
    "cached": true,
    "current_us_aqi": 230.0,
    "current_pm2_5": 65.4,
    "current_pm10": 67.3,
    "current_no2": 16.6,
    "hourly": [
      {
        "time": "2026-11-29T14:00",
        "hour": 14,
        "us_aqi": 230.0,
        "pm2_5": 65.4,
        "pm10": 67.3,
        "nitrogen_dioxide": 16.6
      }
    ]
  },
  "risk": {
    "aqi": 230.0,
    "pm2_5": 65.4,
    "pm10": 67.3,
    "no2": 16.6,
    "who_pm25_ratio": 4.4,
    "risk_level": "very_unhealthy",
    "risk_label_en": "Very Unhealthy",
    "risk_label_hi": "बहुत अस्वस्थ",
    "risk_icon": "skull",
    "sensitive_household": true,
    "best_outdoor_window": {
      "start_hour": 19,
      "end_hour": 21,
      "label": "19:00-21:00",
      "avg_aqi": 223.0,
      "peak_aqi": 223.0
    },
    "worst_outdoor_window": {
      "start_hour": 10,
      "end_hour": 12,
      "label": "10:00-12:00",
      "avg_aqi": 238.5,
      "peak_aqi": 239.0
    },
    "mask_rule": "n95_ffp2_strict_fit_required",
    "outdoor_rule": "avoid_non_essential_outdoor_exit",
    "exercise_rule": "rest_or_gentle_indoor_stretching",
    "school_rule": "keep_children_indoors_mask_commute",
    "ventilation_rule": "seal_gaps_brief_vent_only_if_safe_19:00-21:00",
    "purifier_rule": "wet_mop_seal_drafts_consider_hepa_cadr",
    "commute_rule": "switch_to_metro_bus_or_carpool_recirculate_ac",
    "cooking_rule": "use_exhaust_hood_lid_consider_induction"
  },
  "impacts": [
    {
      "id": "window_timing",
      "section": "day_plan",
      "metric_label": "Peak avoidance",
      "value_text": "-16 AQI points vs peak hour (65.4 vs 15 ug/m3 WHO 24h target)",
      "source_citation": "Open-Meteo live forecast & WHO 2021 AQG (15 ug/m3 24h PM2.5)"
    },
    {
      "id": "mask_protection",
      "section": "day_plan",
      "metric_label": "Mask filtration",
      "value_text": "80% conservative exposure drop (95% filter rating)",
      "source_citation": "NIOSH 42 CFR Part 84 N95 standard (95% at 0.3 um)"
    }
  ],
  "advice": {
    "summary": "Air quality in Delhi is Very Unhealthy with an AQI of 230.0 and PM2.5 at 65.4 ug/m3 (4.4x WHO guideline). For households with children and asthma, keep exposure minimal, avoid outdoor exertion, seal indoor living spaces, and wear tight-fitting N95 masks for essential travel.",
    "day_plan": [
      {
        "title": "Avoid Peak Pollution Window",
        "action": "Keep children and family members indoors during the worst window of 10:00-12:00, postponing any outdoor tasks to 19:00-21:00.",
        "why_it_matters": "Helps achieve -16 AQI points vs peak hour (65.4 vs 15 ug/m3 WHO 24h target) per Open-Meteo live forecast & WHO 2021 AQG (15 ug/m3 24h PM2.5).",
        "impact_badge": "-16 AQI points vs peak hour"
      }
    ],
    "indoor_hacks": [
      {
        "title": "Seal Air Infiltration and Wet-Mop",
        "action": "Keep apartment doors and windows sealed, and damp-mop floors instead of sweeping to trap settled dust without stirring particulates.",
        "why_it_matters": "Follows guidance where Timed sealing + wet mopping; HEPA adds ~50% indoor PM2.5 drop as cited by US DOE/EPA True HEPA standard (99.97% at 0.3 um).",
        "impact_badge": "Timed sealing + wet mopping"
      }
    ],
    "low_emission_swaps": [
      {
        "title": "Swap Car Commute for Metro Transit",
        "action": "Switch your daily drive to the metro system, or set car air conditioning strictly to internal recirculation if driving is necessary.",
        "why_it_matters": "Results in ~1.35 kg CO2e/day avoided (10 km car - metro) based on UK DEFRA/DESNZ conversion factors (car 164 g/km, metro 29 g/pkm).",
        "impact_badge": "~1.35 kg CO2e/day avoided"
      }
    ],
    "language": "en",
    "source": "gemini"
  }
}
```

### Error Codes

| Status Code | Meaning | Cause |
| :--- | :--- | :--- |
| `400` / `422` | Validation Error | Missing city/coordinates, malformed JSON, or out-of-range inputs |
| `404` | Location Not Found | Open-Meteo geocoding returned no matching city |
| `413` | Payload Too Large | Request body exceeded 16 KB raw byte limit |
| `429` | Too Many Requests | Client IP exceeded 30 requests/minute rate limit |
| `500` | Internal Error | Unhandled server error (returns generic message; no stack trace leaked) |
| `503` | Service Unavailable | Upstream Open-Meteo API temporarily unreachable |

---

## 16. Built with Google Antigravity

This project was engineered using **Google Antigravity** across staged development and verification loops:
- **Architecture & Grounding:** Structured modular FastAPI backend separating deterministic math (`risk_engine.py`, `impact_calc.py`) from LLM generation (`advice_generator.py`).
- **Security Hardening:** Iteratively audited and fixed proxy header spoofing, chunked body-cap enforcement, CSP rules, and Secret Manager IAM isolation.
- **Automated Quality & Accessibility Loops:** Executed `ruff`, strict `mypy`, `bandit`, `pip-audit`, `pytest`, and `axe-core` WCAG 2.2 AA verification after every change before pushing and deploying to Cloud Run.

---

## 17. Changelog & License

- See [CHANGES.md](CHANGES.md) for the full release history (`v1.0.0`, `v1.1.0`, `v1.1.1`, `v1.2.0`, `v1.3.0`).
- Licensed under the [MIT License](LICENSE).
