"""Dependencias FastAPI (injecao das implementacoes nas portas)."""
from __future__ import annotations

from typing import Iterator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.use_cases import (
    GetAnalysisStatus,
    ListAnalyses,
    UpdateAnalysisStatus,
    UploadDiagram,
)
from app.config import get_settings
from app.infrastructure.db import session_scope
from app.infrastructure.messaging import RabbitMQPublisher
from app.infrastructure.repositories import SqlAnalysisRepository
from app.infrastructure.storage import MinioObjectStorage

_publisher_singleton: RabbitMQPublisher | None = None
_storage_singleton: MinioObjectStorage | None = None


def get_publisher() -> RabbitMQPublisher:
    global _publisher_singleton
    if _publisher_singleton is None:
        _publisher_singleton = RabbitMQPublisher()
    return _publisher_singleton


def get_storage() -> MinioObjectStorage:
    global _storage_singleton
    if _storage_singleton is None:
        _storage_singleton = MinioObjectStorage()
    return _storage_singleton


def get_session() -> Iterator[Session]:
    yield from session_scope()


def get_repository(session: Session = Depends(get_session)) -> SqlAnalysisRepository:
    return SqlAnalysisRepository(session)


def get_upload_use_case(
    repo: SqlAnalysisRepository = Depends(get_repository),
) -> UploadDiagram:
    return UploadDiagram(
        repository=repo,
        storage=get_storage(),
        publisher=get_publisher(),
        max_upload_bytes=get_settings().max_upload_bytes,
    )


def get_status_use_case(
    repo: SqlAnalysisRepository = Depends(get_repository),
) -> GetAnalysisStatus:
    return GetAnalysisStatus(repository=repo)


def get_list_use_case(
    repo: SqlAnalysisRepository = Depends(get_repository),
) -> ListAnalyses:
    return ListAnalyses(repository=repo)


def get_update_use_case(
    repo: SqlAnalysisRepository = Depends(get_repository),
) -> UpdateAnalysisStatus:
    return UpdateAnalysisStatus(repository=repo)
