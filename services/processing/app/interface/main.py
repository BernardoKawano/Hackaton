"""Bootstrap do servico de processamento.

Sobe um pequeno HTTP (FastAPI) para `/health` e roda em paralelo o consumer da fila
`analysis.requested`.
"""
from __future__ import annotations

import asyncio
from uuid import UUID

import structlog
import uvicorn
from fastapi import FastAPI

from app.application.analyze_diagram import AnalyzeDiagram
from app.config import get_settings
from app.infrastructure.ai.factory import build_ai_provider
from app.infrastructure.db import healthcheck as db_health, init_db
from app.infrastructure.messaging import RabbitMQConsumer, RabbitMQPublisher
from app.infrastructure.repositories import SqlProcessingResultRepository
from app.infrastructure.storage import MinioDiagramSource
from app.logging_setup import configure_logging

log = structlog.get_logger(__name__)


def build_http_app() -> FastAPI:
    app = FastAPI(title="FSS - Processing", version="0.1.0")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok" if db_health() else "degraded"}

    @app.get("/")
    def root() -> dict:
        return {"service": "processing", "ai_provider": get_settings().ai_provider}

    return app


async def run_consumer() -> None:
    settings = get_settings()
    publisher = RabbitMQPublisher()
    use_case = AnalyzeDiagram(
        source=MinioDiagramSource(),
        ai=build_ai_provider(),
        publisher=publisher,
        repository=SqlProcessingResultRepository(),
        max_retries=settings.ai_max_retries,
    )
    consumer = RabbitMQConsumer("analysis.requested")

    async def handle(payload: dict) -> None:
        await use_case.execute(
            analysis_id=UUID(payload["analysis_id"]),
            object_key=payload["object_key"],
            content_type=payload["content_type"],
        )

    try:
        await consumer.consume(handle)
    finally:
        await publisher.close()
        await consumer.close()


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level, settings.log_format)
    log.info("processing.boot", ai_provider=settings.ai_provider)

    init_db()
    app = build_http_app()
    config = uvicorn.Config(app, host="0.0.0.0", port=settings.processing_port, log_level="info")
    server = uvicorn.Server(config)

    await asyncio.gather(server.serve(), run_consumer())


if __name__ == "__main__":
    asyncio.run(main())
