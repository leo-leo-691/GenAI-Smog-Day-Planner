# Changelog — Deployed Version Summary

## v1.1.1 — Final Hackathon Polish & Documentation Overhaul (`main`)

- **Single Source of Truth Versioning**: Consolidated version `1.1.0` across `core/config.py` (`Settings.app_version`), `main.py`, `api/routes.py` (`/health` and `/healthz` responses), and `pyproject.toml`.
- **Security & Compliance**: Added `SECURITY.md` (secrets management, vulnerability disclosure, security controls), MIT `LICENSE`, and `.github/dependabot.yml` for weekly `pip` and `github-actions` security updates.
- **UI Polish**: Added explicit `[hidden] { display: none !important; }` CSS rule in `static/styles.css` so unpopulated results stay hidden until a plan is generated.
- **Documentation & Visuals**: Rewrote `README.md` with GitHub-rendered Mermaid architecture/sequence/decision/CI diagrams, verified live API examples, live app screenshots (`docs/screenshots/`), and synced test/coverage metrics (`51 passed`, `96.19%` coverage; `3` frontend unit tests; `46` automated `axe-core` WCAG 2.2 AA checks).

## v1.1.0 — Gemini 3.8 Flash, Secret Manager Integration & Client Caching (`main`)

- **Gemini Model Upgrade**: Standardized on `gemini-3.8-flash` across application defaults, configuration, and documentation.
- **Google Secret Manager**: Integrated API key injection via Google Secret Manager mounted directly as an environment variable at runtime on Cloud Run (`--set-secrets "GEMINI_API_KEY=my-api-key:latest"`). No secrets stored in repository, code, or images.
- **Client Caching & Efficiency**: Added singleton client caching (`_get_client` via `@lru_cache(maxsize=1)`) in `services/advice_generator.py` to reuse the Google GenAI client instance across requests, reducing overhead and streamlining exception handling.
- **Cloud Run Proxy Rate Limiting**: Enabled `TRUSTED_PROXY_COUNT=1` on Cloud Run behind Google Front End so rate limiting is enforced per actual client IP rather than the shared proxy socket peer (`TRUSTED_PROXY_COUNT=0` locally).
- **Health Check Endpoints**: Verified both `/health` and `/healthz` endpoints for full compatibility with Google Cloud Run front-end ingress.
- **Documentation Consistency**: Synchronized test counts and coverage across README and changelog (`51 passed`, `96.36%` coverage with `--cov-fail-under=95`).

## v1.0.0 — Initial Production Release (`main`)

### Core Capabilities
- **Live & Forecast Air Quality (`services/aqi_client.py`)**: Integrated keyless Open-Meteo Geocoding and Air Quality APIs (`us_aqi`, `pm2_5`, `pm10`, `nitrogen_dioxide`) with async retries, explicit timeouts, and a 15-minute bounded LRU+TTL cache.
- **Deterministic Risk Engine (`services/risk_engine.py`)**: Implemented US EPA 2024 AQI categorization (`Good` through `Hazardous`), sensitive household rule escalation (`kids`, `elderly`, `asthma`), and 24-hour forecast scanning to identify best and worst 2-hour daytime outdoor windows.
- **Documented Impact Calculator (`services/impact_calc.py`)**: Added quantitative exposure and emissions estimates backed by named constants citing WHO 2021, NIOSH 42 CFR Part 84, US DOE/EPA True HEPA, UK DEFRA/DESNZ, and CCAC evaluations.
- **Grounded Gemini Advice & Fallback (`services/advice_generator.py`)**: Integrated server-side `google-genai` structured JSON generation with `<USER_PROFILE_DATA>` prompt-injection isolation and automatic bilingual (`en` / `hi`) deterministic fallback.

### API, Security & Frontend
- **FastAPI Backend (`main.py`, `api/`)**: Added `/health`, `/healthz`, and `/api/v1/plan` endpoints, GZip compression, strict CORS, 16 KB API payload cap (`413`), per-IP sliding-window rate limiting (`429`), secret-redacting JSON logs (`core/logging.py`), and defense-in-depth security headers (`CSP`, `nosniff`, `DENY`, `Permissions-Policy`, `COOP`).
- **Accessible Frontend (`static/`)**: Built zero-framework semantic HTML/CSS/vanilla JS UI meeting WCAG 2.2 AA (skip link, labelled controls, keyboard focus rings, `aria-live` updates, non-color risk indicators, `prefers-reduced-motion`, 200% zoom responsiveness, browser GPS support, and English/Hindi toggle).

### Quality, Testing & Deployment
- **Quality Gates & CI (`.github/workflows/ci.yml`)**: Enforced `ruff`, strict `mypy`, `bandit`, `pip-audit`, and `pytest` (`>=95%` coverage gate; achieved `51 passed` at `96.36%` coverage).
- **Containerization (`Dockerfile`, `.dockerignore`)**: Added non-root Python 3.12 slim container configured for Google Cloud Run.
