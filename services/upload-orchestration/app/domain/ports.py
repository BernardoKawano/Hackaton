"""Portas (interfaces) que o dominio espera da infraestrutura."""
from __future__ import annotations

from typing import Protocol, Sequence
from uuid import UUID

from app.domain.analysis import Analysis


class AnalysisRepository(Protocol):
    def save(self, analysis: Analysis) -> Analysis: ...
    def get(self, analysis_id: UUID) -> Analysis | None: ...
    def list(self, limit: int, offset: int) -> tuple[Sequence[Analysis], int]: ...


class ObjectStorage(Protocol):
    def put(self, object_key: str, data: bytes, content_type: str) -> None: ...


class EventPublisher(Protocol):
    async def publish(self, routing_key: str, payload: dict) -> None: ...
