"""Bootstrap do servico Reports: HTTP + consumer de analysis.completed."""
from __future__ import annotations

import asyncio
from uuid import UUID

import structlog
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fss_shared import AIAnalysisResult

from app.application.use_cases import GenerateReport
from app.config import get_settings
from app.infrastructure.db import SessionLocal, healthcheck as db_health, init_db
from app.infrastructure.messaging import RabbitMQConsumer
from app.infrastructure.repositories import SqlReportRepository
from app.interface.routers import router
from app.logging_setup import configure_logging

log = structlog.get_logger(__name__)


def build_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="FSS - Reports", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # gateway centraliza CORS publico; aqui rede interna
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok" if db_health() else "degraded"}

    return app


async def run_consumer() -> None:
    consumer = RabbitMQConsumer("analysis.completed")

    async def handle(payload: dict) -> None:
        analysis_id = UUID(payload["analysis_id"])
        result = AIAnalysisResult.model_validate(payload["result"])
        with SessionLocal() as s:
            uc = GenerateReport(repository=SqlReportRepository(s))
            uc.execute(analysis_id, result)
            s.commit()

    try:
        await consumer.consume(handle)
    finally:
        await consumer.close()


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level, settings.log_format)
    log.info("reports.boot")
    init_db()

    app = build_app()
    config = uvicorn.Config(app, host="0.0.0.0", port=settings.reports_port, log_level="info")
    server = uvicorn.Server(config)

    await asyncio.gather(server.serve(), run_consumer())


if __name__ == "__main__":
    asyncio.run(main())
