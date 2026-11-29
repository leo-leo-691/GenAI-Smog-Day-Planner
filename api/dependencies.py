"""FastAPI dependency providers for settings and shared service clients."""

from typing import Annotated

from fastapi import Depends, Request

from core.config import Settings, get_settings
from services.aqi_client import OpenMeteoClient


def get_app_settings(request: Request) -> Settings:
    """Resolve application Settings from FastAPI state or environment defaults."""
    state_settings: Settings | None = getattr(request.app.state, "settings", None)
    return state_settings if state_settings is not None else get_settings()


def get_aqi_client(request: Request) -> OpenMeteoClient:
    """Resolve the application-scoped OpenMeteoClient from FastAPI state."""
    client: OpenMeteoClient | None = getattr(request.app.state, "aqi_client", None)
    if client is None:
        client = OpenMeteoClient(get_app_settings(request))
        request.app.state.aqi_client = client
    return client


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
AqiClientDep = Annotated[OpenMeteoClient, Depends(get_aqi_client)]
