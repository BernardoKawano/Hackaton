"""Configuracao centralizada via env vars (12-factor)."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "upload-orchestration"
    log_level: str = "INFO"
    log_format: str = "json"

    database_url: str = Field(
        default="postgresql+psycopg://fiap:fiap_local_pwd@localhost:5432/uploads_db"
    )

    minio_endpoint: str = "minio:9000"
    minio_root_user: str = "fiap"
    minio_root_password: str = "fiap_local_pwd"
    minio_bucket: str = "diagrams"
    minio_secure: bool = False

    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    rabbitmq_user: str = "fiap"
    rabbitmq_password: str = "fiap_local_pwd"
    rabbitmq_vhost: str = "/"
    rabbitmq_exchange: str = "analysis.events"

    max_upload_mb: int = 10
    allowed_origins: str = "http://localhost:5173,http://localhost"

    @property
    def amqp_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}{self.rabbitmq_vhost}"
        )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
