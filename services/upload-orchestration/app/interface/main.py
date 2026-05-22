"""Bootstrap do FastAPI + consumer do evento analysis.completed/failed."""
from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from typing import AsyncIterator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.application.use_cases import UpdateAnalysisStatus
from app.config import get_settings
from app.infrastructure.db import healthcheck as db_healthcheck, init_db, SessionLocal
from app.infrastructure.messaging import RabbitMQConsumer
from app.infrastructure.repositories import SqlAnalysisRepository
from app.infrastructure.storage import MinioObjectStorage
from app.interface.dependencies import get_publisher
from app.interface.routers import router
from app.logging_setup import configure_logging
from fss_shared import AnalysisStatus

log = structlog.get_logger(__name__)


async def _consume_status_events() -> None:
    """Atualiza o status da analise quando o processing termina (sucesso ou falha)."""

    async def handle_completed(payload: dict) -> None:
        analysis_id = payload["analysis_id"]
        with SessionLocal() as s:
            uc = UpdateAnalysisStatus(repository=SqlAnalysisRepository(s))
            uc.execute(analysis_id=analysis_id, new_status=AnalysisStatus.ANALISADO)
            s.commit()

    async def handle_failed(payload: dict) -> None:
        analysis_id = payload["analysis_id"]
        msg = payload.get("error_message")
        with SessionLocal() as s:
            uc = UpdateAnalysisStatus(repository=SqlAnalysisRepository(s))
            uc.execute(analysis_id=analysis_id, new_status=AnalysisStatus.ERRO, error=msg)
            s.commit()

    completed_consumer = RabbitMQConsumer("analysis.completed")
    failed_consumer = RabbitMQConsumer("analysis.failed")

    # Cada consumer roda em sua propria task; nao bloqueiam um ao outro.
    await asyncio.gather(
        completed_consumer.consume(handle_completed),
        failed_consumer.consume(handle_failed),
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level, settings.log_format)
    log.info("service.starting", service=settings.service_name)

    init_db()
    # Garante que MinIO esteja preparado.
    MinioObjectStorage()

    consumer_task = asyncio.create_task(_consume_status_events())
    try:
        yield
    finally:
        consumer_task.cancel()
        try:
            await consumer_task
        except (asyncio.CancelledError, Exception):
            pass
        publisher = get_publisher()
        await publisher.close()
        log.info("service.stopped")


app = FastAPI(title="FSS - Upload & Orchestration", version="0.1.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok" if db_healthcheck() else "degraded"}
