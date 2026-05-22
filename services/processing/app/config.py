"""Configuracao do servico de processamento."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "processing"
    log_level: str = "INFO"
    log_format: str = "json"

    database_url: str = Field(
        default="postgresql+psycopg://fiap:fiap_local_pwd@localhost:5432/processing_db"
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

    # IA
    ai_provider: str = "mock"  # mock | gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    ai_max_retries: int = 1
    ai_timeout_seconds: int = 60

    processing_port: int = 8002

    @property
    def amqp_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}{self.rabbitmq_vhost}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
