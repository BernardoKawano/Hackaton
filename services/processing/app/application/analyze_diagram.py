"""Caso de uso AnalyzeDiagram - orquestra o pipeline de IA."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import structlog
from fss_shared import AnalysisCompletedEvent, AnalysisFailedEvent

from app.domain.errors import AIInvalidOutputError, AIProviderError, StorageError
from app.domain.ports import AIProvider, DiagramSource, EventPublisher, ProcessingResultRepository

log = structlog.get_logger(__name__)


@dataclass
class AnalyzeDiagram:
    source: DiagramSource
    ai: AIProvider
    publisher: EventPublisher
    repository: ProcessingResultRepository
    max_retries: int = 1

    async def execute(self, *, analysis_id: UUID, object_key: str, content_type: str) -> None:
        bind_log = log.bind(analysis_id=str(analysis_id))
        bind_log.info("processing.started")

        try:
            data, _ = self.source.fetch(object_key)
        except StorageError as exc:
            await self._publish_failure(analysis_id, exc.code, str(exc))
            return

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                result = await self.ai.analyze(data, content_type)
                self.repository.save(analysis_id, result)
                event = AnalysisCompletedEvent(analysis_id=analysis_id, result=result)
                await self.publisher.publish(
                    "analysis.completed", event.model_dump(mode="json")
                )
                bind_log.info("processing.completed", attempts=attempt + 1)
                return
            except AIInvalidOutputError as exc:
                bind_log.warning("ai.invalid_output", attempt=attempt, error=str(exc))
                last_error = exc
                continue
            except AIProviderError as exc:
                bind_log.warning("ai.provider_error", attempt=attempt, error=str(exc))
                last_error = exc
                continue

        # Esgotou retries
        code = getattr(last_error, "code", "AI_PROVIDER_ERROR")
        msg = str(last_error) if last_error else "Falha desconhecida na IA."
        await self._publish_failure(analysis_id, code, msg)

    async def _publish_failure(
        self, analysis_id: UUID, error_code: str, error_message: str
    ) -> None:
        self.repository.save_failure(analysis_id, error_code, error_message)
        event = AnalysisFailedEvent(
            analysis_id=analysis_id, error_code=error_code, error_message=error_message
        )
        await self.publisher.publish("analysis.failed", event.model_dump(mode="json"))
        log.warning(
            "processing.failed",
            analysis_id=str(analysis_id),
            error_code=error_code,
            error=error_message,
        )
