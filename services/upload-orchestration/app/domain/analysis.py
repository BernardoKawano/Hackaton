"""Entidade de dominio Analysis e regras puras (sem dependencia de framework)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from fss_shared import AnalysisStatus

ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
    {"image/png", "image/jpeg", "image/jpg", "application/pdf"}
)


class DomainError(Exception):
    """Erro semantico de dominio."""

    code: str = "DOMAIN_ERROR"

    def __init__(self, message: str, code: Optional[str] = None) -> None:
        super().__init__(message)
        if code:
            self.code = code


class InvalidFileTypeError(DomainError):
    code = "INVALID_FILE_TYPE"


class FileTooLargeError(DomainError):
    code = "FILE_TOO_LARGE"


class InvalidStatusTransitionError(DomainError):
    code = "INVALID_STATUS_TRANSITION"


_VALID_TRANSITIONS: dict[AnalysisStatus, set[AnalysisStatus]] = {
    AnalysisStatus.RECEBIDO: {AnalysisStatus.EM_PROCESSAMENTO, AnalysisStatus.ERRO},
    AnalysisStatus.EM_PROCESSAMENTO: {AnalysisStatus.ANALISADO, AnalysisStatus.ERRO},
    AnalysisStatus.ANALISADO: set(),
    AnalysisStatus.ERRO: set(),
}


@dataclass
class Analysis:
    """Representa um pedido de analise. Toda mudanca de estado eh validada aqui."""

    id: UUID = field(default_factory=uuid4)
    filename: str = ""
    content_type: str = ""
    size_bytes: int = 0
    object_key: str = ""
    status: AnalysisStatus = AnalysisStatus.RECEBIDO
    error: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def create(
        cls,
        *,
        filename: str,
        content_type: str,
        size_bytes: int,
        max_size_bytes: int,
    ) -> "Analysis":
        cls._validate_creation(content_type, size_bytes, max_size_bytes)
        instance = cls(
            filename=filename.strip()[:255] or "diagram",
            content_type=content_type,
            size_bytes=size_bytes,
        )
        instance.object_key = f"diagrams/{instance.id}"
        return instance

    @staticmethod
    def _validate_creation(content_type: str, size_bytes: int, max_size_bytes: int) -> None:
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise InvalidFileTypeError(
                f"Tipo nao suportado: {content_type}. Aceitos: {sorted(ALLOWED_CONTENT_TYPES)}"
            )
        if size_bytes <= 0:
            raise InvalidFileTypeError("Arquivo vazio.")
        if size_bytes > max_size_bytes:
            raise FileTooLargeError(
                f"Arquivo de {size_bytes} bytes excede o limite de {max_size_bytes} bytes."
            )

    def transition_to(self, new_status: AnalysisStatus, error: Optional[str] = None) -> None:
        allowed = _VALID_TRANSITIONS.get(self.status, set())
        if new_status not in allowed:
            raise InvalidStatusTransitionError(
                f"Transicao invalida: {self.status} -> {new_status}"
            )
        self.status = new_status
        self.error = error
        self.updated_at = datetime.now(timezone.utc)
