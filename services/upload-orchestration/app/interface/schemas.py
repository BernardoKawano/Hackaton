"""Schemas (Pydantic) usados nas rotas HTTP. Convertem entre dominio e API."""
from __future__ import annotations

from fss_shared import AnalysisDTO

from app.domain.analysis import Analysis


def analysis_to_dto(a: Analysis) -> AnalysisDTO:
    return AnalysisDTO(
        id=a.id,
        status=a.status,
        filename=a.filename,
        content_type=a.content_type,
        size_bytes=a.size_bytes,
        created_at=a.created_at,
        updated_at=a.updated_at,
        error=a.error,
    )
