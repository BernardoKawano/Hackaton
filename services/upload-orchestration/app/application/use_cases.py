"""Casos de uso (application layer). Coordena dominio + portas."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence
from uuid import UUID

import structlog
from fss_shared import AnalysisRequestedEvent, AnalysisStatus

from app.domain.analysis import Analysis
from app.domain.ports import AnalysisRepository, EventPublisher, ObjectStorage

log = structlog.get_logger(__name__)


@dataclass
class UploadDiagram:
    repository: AnalysisRepository
    storage: ObjectStorage
    publisher: EventPublisher
    max_upload_bytes: int

    async def execute(
        self,
        *,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> Analysis:
        analysis = Analysis.create(
            filename=filename,
            content_type=content_type,
            size_bytes=len(data),
            max_size_bytes=self.max_upload_bytes,
        )
        self.storage.put(analysis.object_key, data, content_type)
        saved = self.repository.save(analysis)

        event = AnalysisRequestedEvent(
            analysis_id=saved.id,
            object_key=saved.object_key,
            content_type=saved.content_type,
            filename=saved.filename,
        )
        await self.publisher.publish("analysis.requested", event.model_dump(mode="json"))

        log.info(
            "analysis.created",
            analysis_id=str(saved.id),
            content_type=saved.content_type,
            size=saved.size_bytes,
        )
        return saved


@dataclass
class GetAnalysisStatus:
    repository: AnalysisRepository

    def execute(self, analysis_id: UUID) -> Analysis | None:
        return self.repository.get(analysis_id)


@dataclass
class ListAnalyses:
    repository: AnalysisRepository

    def execute(self, *, limit: int, offset: int) -> tuple[Sequence[Analysis], int]:
        limit = max(1, min(limit, 100))
        offset = max(0, offset)
        return self.repository.list(limit=limit, offset=offset)


@dataclass
class UpdateAnalysisStatus:
    """Aplicado por consumers de eventos (analysis.completed/failed)."""

    repository: AnalysisRepository

    def execute(
        self,
        analysis_id: UUID,
        new_status: AnalysisStatus,
        error: str | None = None,
    ) -> Analysis | None:
        analysis = self.repository.get(analysis_id)
        if analysis is None:
            return None
        analysis.transition_to(new_status, error=error)
        return self.repository.save(analysis)
