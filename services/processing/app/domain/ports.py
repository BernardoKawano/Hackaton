"""Portas (Hexagonal) que o caso de uso precisa."""
from __future__ import annotations

from typing import Protocol
from uuid import UUID

from fss_shared import AIAnalysisResult


class DiagramSource(Protocol):
    """Adapter para baixar o diagrama do storage."""

    def fetch(self, object_key: str) -> tuple[bytes, str]:
        """Retorna (bytes, content_type). Levanta StorageError em falha."""
        ...


class AIProvider(Protocol):
    """Porta para o provedor de IA. MockProvider e GeminiProvider implementam."""

    async def analyze(self, image_bytes: bytes, content_type: str) -> AIAnalysisResult:
        ...


class EventPublisher(Protocol):
    async def publish(self, routing_key: str, payload: dict) -> None:
        ...


class ProcessingResultRepository(Protocol):
    """Persiste o resultado bruto da analise no banco do processing."""

    def save(self, analysis_id: UUID, result: AIAnalysisResult) -> None: ...
    def save_failure(self, analysis_id: UUID, error_code: str, error_message: str) -> None: ...
