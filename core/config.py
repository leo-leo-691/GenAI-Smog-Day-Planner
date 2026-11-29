"""Centralized application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with safe defaults and server-only secret handling."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Smog-Day Planner"
    app_version: str = "1.3.0"
    environment: str = Field(
        default="development",
        pattern="^(development|staging|production|test)$",
    )
    log_level: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    port: int = Field(default=8080, ge=1, le=65535)

    allowed_origins: str = "http://localhost:8080,http://127.0.0.1:8080"

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = Field(default=25.0, ge=1.0, le=60.0)

    aqi_api_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    geocoding_api_url: str = "https://geocoding-api.open-meteo.com/v1/search"
    http_timeout_seconds: float = Field(default=8.0, ge=1.0, le=30.0)
    http_max_retries: int = Field(default=2, ge=0, le=5)

    aqi_cache_ttl_seconds: int = Field(default=900, ge=60, le=3600)
    aqi_cache_max_entries: int = Field(default=256, ge=16, le=4096)

    rate_limit_requests: int = Field(default=30, ge=1, le=1000)
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    trusted_proxy_count: int = Field(default=0, ge=0, le=10)

    def parsed_allowed_origins(self) -> list[str]:
        """Return validated list of allowed CORS origins."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
