# Changelog — Deployed Version Summary

## v1.0.0 — Initial Production Release (`main`)

### Core Capabilities
- **Live & Forecast Air Quality (`services/aqi_client.py`)**: Integrated keyless Open-Meteo Geocoding and Air Quality APIs (`us_aqi`, `pm2_5`, `pm10`, `nitrogen_dioxide`) with async retries, explicit timeouts, and a 15-minute bounded LRU+TTL cache.
- **Deterministic Risk Engine (`services/risk_engine.py`)**: Implemented US EPA 2024 AQI categorization (`Good` through `Hazardous`), sensitive household rule escalation (`kids`, `elderly`, `asthma`), and 24-hour forecast scanning to identify best and worst 2-hour daytime outdoor windows.
- **Documented Impact Calculator (`services/impact_calc.py`)**: Added quantitative exposure and emissions estimates backed by named constants citing WHO 2021, NIOSH 42 CFR Part 84, US DOE/EPA True HEPA, UK DEFRA/DESNZ, and CCAC evaluations.
- **Grounded Gemini Advice & Fallback (`services/advice_generator.py`)**: Integrated server-side `google-genai` structured JSON generation (`gemini-2.5-flash`) with `<USER_PROFILE_DATA>` prompt-injection isolation and automatic bilingual (`en` / `hi`) deterministic fallback.

### API, Security & Frontend
- **FastAPI Backend (`main.py`, `api/`)**: Added `/healthz` and `/api/v1/plan` endpoints, GZip compression, strict CORS, 16 KB API payload cap (`413`), per-IP sliding-window rate limiting (`429`), secret-redacting JSON logs (`core/logging.py`), and defense-in-depth security headers (`CSP`, `nosniff`, `DENY`, `Permissions-Policy`, `COOP`).
- **Accessible Frontend (`static/`)**: Built zero-framework semantic HTML/CSS/vanilla JS UI meeting WCAG 2.2 AA (skip link, labelled controls, keyboard focus rings, `aria-live` updates, non-color risk indicators, `prefers-reduced-motion`, 200% zoom responsiveness, browser GPS support, and English/Hindi toggle).

### Quality, Testing & Deployment
- **Quality Gates & CI (`.github/workflows/ci.yml`)**: Enforced `ruff`, strict `mypy`, `bandit`, `pip-audit`, and `pytest` (`>=85%` coverage gate; achieved `47 passed` at `95.67%` coverage).
- **Containerization (`Dockerfile`, `.dockerignore`)**: Added non-root Python 3.12 slim container configured for Google Cloud Run.
