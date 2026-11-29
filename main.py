"""FastAPI application factory, lifespan management, and static frontend hosting."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api.middleware import (
    MaxBodySizeMiddleware,
    SecurityAndRateLimitMiddleware,
    SlidingWindowRateLimiter,
)
from api.routes import router as api_router
from core.config import Settings, get_settings
from core.logging import configure_logging, get_logger
from services.aqi_client import OpenMeteoClient

logger = get_logger(__name__)
_STATIC_DIR = Path(__file__).resolve().parent / "static"


def _configure_middleware(application: FastAPI, settings: Settings) -> None:
    """Attach body-cap, security headers, rate-limit, GZip, and CORS middleware."""
    limiter = SlidingWindowRateLimiter(
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
    application.add_middleware(MaxBodySizeMiddleware)
    application.add_middleware(
        SecurityAndRateLimitMiddleware,
        limiter=limiter,
        trusted_proxy_count=settings.trusted_proxy_count,
    )
    application.add_middleware(GZipMiddleware, minimum_size=500)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.parsed_allowed_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )


def create_app(
    settings: Settings | None = None,
    aqi_client: OpenMeteoClient | None = None,
) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        """Manage startup creation and graceful shutdown of OpenMeteoClient."""
        if getattr(application.state, "aqi_client", None) is None:
            application.state.aqi_client = OpenMeteoClient(resolved_settings)
        try:
            yield
        finally:
            active_client: OpenMeteoClient | None = getattr(application.state, "aqi_client", None)
            if active_client is not None:
                await active_client.aclose()

    is_prod = resolved_settings.environment == "production"
    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        lifespan=lifespan,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
    )
    application.state.settings = resolved_settings
    if aqi_client is not None:
        application.state.aqi_client = aqi_client
    _configure_middleware(application, resolved_settings)

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Never leak stack traces or internal details to HTTP clients."""
        logger.error("Unhandled server error on %s: %s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred."},
        )

    application.include_router(api_router)
    application.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    @application.get("/", include_in_schema=False)
    async def serve_index() -> FileResponse:
        """Serve the accessible semantic HTML frontend."""
        return FileResponse(_STATIC_DIR / "index.html")

    return application


app = create_app()
