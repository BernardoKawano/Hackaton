"""Configuracao do API Gateway / BFF."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "api-gateway"
    log_level: str = "INFO"
    log_format: str = "json"

    upload_service_url: str = "http://upload-orchestration:8001"
    reports_service_url: str = "http://reports:8003"

    allowed_origins: str = "http://localhost:5173,http://localhost"
    max_upload_mb: int = 10
    rate_limit_per_minute: int = 30

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
