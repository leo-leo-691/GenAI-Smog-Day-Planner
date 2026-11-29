# Changelog — Deployed Version Summary

## v1.3.0 — Idiomatic DI, Lifespan Pooling, Narrow Exceptions & Full JS Tooling (`main`)

- **Narrow Exception Handling (`services/advice_generator.py`)**: Replaced broad `except Exception` with explicit catching of `(genai_errors.APIError, TimeoutError, pydantic.ValidationError, ValueError, httpx.HTTPError)` backed by parametrised tests verifying deterministic fallback on each failure mode.
- **Idiomatic FastAPI Dependency Injection & Lifespan (`api/dependencies.py`, `api/routes.py`, `main.py`, `services/aqi_client.py`)**: Introduced `SettingsDep` and `AqiClientDep` (`Annotated[..., Depends(...)]`) plus a FastAPI `lifespan` context manager that initializes `OpenMeteoClient` (reusing one `httpx.AsyncClient` connection pool) and closes it cleanly on shutdown.
- **Shared Pytest Fixtures (`tests/conftest.py`)**: Deduplicated repeated `Settings`, profile, air quality, and mocked client setup across backend test files while raising total coverage to `97.24%` (`62 passed`).
- **Frontend Tooling & DOM Registry (`static/js/dom.js`, `package.json`, `eslint.config.js`, `.prettierrc`, `jsconfig.json`)**: Added a centralized, frozen `getDom()` lookup registry, `// @ts-check` JSDoc types across all 6 JS modules (`<= 30` lines/function), ESLint, Prettier, TypeScript `checkJs`, `package-lock.json`, expanded frontend unit tests (`7 passed`), and updated CI & `.pre-commit-config.yaml`.

## v1.2.0 — Maintainability Refactor & Stricter Quality Gates (`main`)

Refactor for maintainability: enums, data-driven i18n fallback, planner service, complexity at most 10, ES-module frontend, stricter ruff.

- **Shared Vocabulary (`services/constants.py`)**: Introduced `StrEnum` types (`HouseholdMember`, `CommuteMode`, `CookingFuel`, `HomeType`, `Language`, `RiskLevel`, `AdviceSource`, `AdviceSection`) and frozen sets (`HIGH_EMISSION_COMMUTES`, `SOLID_FUELS`, `GAS_FUELS`, `HIGH_SMOG_RISK_LEVELS`, `DRAFTY_HOME_TYPES`) replacing raw string literals across services and schemas.
- **Data-Driven Fallback (`services/i18n.py`, `services/advice_generator.py`)**: Replaced duplicated `_fallback_en`/`_fallback_hi` builders with `FALLBACK_TEMPLATES` keyed by `Language`, a single `build_fallback_advice` builder, and focused action helpers (`_choose_purifier_action`, `_choose_cooking_action`, `_choose_commute_action`).
- **Orchestration Service (`services/planner.py`)**: Extracted `build_plan(request, client, settings)` out of `api/routes.py` so the HTTP layer focuses strictly on domain-to-HTTP error mapping.
- **Reduced Complexity (Radon Grade A/B <= 10)**: Refactored `MaxBodySizeMiddleware.__call__` (`_content_length_exceeds`, `_buffer_limited_body`, `_limited_receive`) and `_build_hourly_points` (`_find_start_index`, `_slice_series`, `zip`-based loop). Verified zero functions above Grade B via `radon cc -s -n C api core services main.py`.
- **ES-Module Frontend (`static/js/`)**: Split `static/app.js` cleanly into `state.js`, `i18n.js`, `api.js`, `render.js`, and `main.js` loaded via `<script type="module" src="/static/js/main.js"></script>` with JSDoc comments and unchanged ARIA/DOM markup.
- **Hygiene & Stricter CI**: Enabled Ruff `C90` (`max-complexity = 10`), `PL`, and `D` (Google convention), added `ruff format --check .` to CI, added `.editorconfig` and `.pre-commit-config.yaml`, bumped version to `1.2.0`, and expanded test coverage to `55 passed` at `97.13%` coverage.

## v1.1.1 — Final Hackathon Polish & Documentation Overhaul (`main`)

- **Single Source of Truth Versioning**: Consolidated version `1.1.0` across `core/config.py` (`Settings.app_version`), `main.py`, `api/routes.py` (`/health` and `/healthz` responses), and `pyproject.toml`.
- **Security & Compliance**: Added `SECURITY.md` (secrets management, vulnerability disclosure, security controls) and MIT `LICENSE`.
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
