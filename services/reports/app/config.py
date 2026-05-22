"""Configuracao do servico de Reports."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "reports"
    log_level: str = "INFO"
    log_format: str = "json"

    database_url: str = Field(
        default="postgresql+psycopg://fiap:fiap_local_pwd@localhost:5432/reports_db"
    )

    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    rabbitmq_user: str = "fiap"
    rabbitmq_password: str = "fiap_local_pwd"
    rabbitmq_vhost: str = "/"
    rabbitmq_exchange: str = "analysis.events"

    reports_port: int = 8003

    @property
    def amqp_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}{self.rabbitmq_vhost}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
