"""Implementacao da porta AnalysisRepository sobre SQLAlchemy."""
from __future__ import annotations

from typing import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.analysis import Analysis
from app.infrastructure.db import AnalysisRow
from fss_shared import AnalysisStatus


class SqlAnalysisRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def save(self, analysis: Analysis) -> Analysis:
        row = self._s.get(AnalysisRow, str(analysis.id))
        if row is None:
            row = AnalysisRow(id=str(analysis.id))
            self._s.add(row)
        row.filename = analysis.filename
        row.content_type = analysis.content_type
        row.size_bytes = analysis.size_bytes
        row.object_key = analysis.object_key
        row.status = analysis.status.value
        row.error = analysis.error
        row.created_at = analysis.created_at
        row.updated_at = analysis.updated_at
        self._s.flush()
        return analysis

    def get(self, analysis_id: UUID) -> Analysis | None:
        row = self._s.get(AnalysisRow, str(analysis_id))
        return _to_domain(row) if row else None

    def list(self, limit: int, offset: int) -> tuple[Sequence[Analysis], int]:
        total = self._s.scalar(select(func.count()).select_from(AnalysisRow)) or 0
        stmt = (
            select(AnalysisRow)
            .order_by(AnalysisRow.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = self._s.scalars(stmt).all()
        return [_to_domain(r) for r in rows], int(total)


def _to_domain(row: AnalysisRow) -> Analysis:
    return Analysis(
        id=UUID(row.id),
        filename=row.filename,
        content_type=row.content_type,
        size_bytes=row.size_bytes,
        object_key=row.object_key,
        status=AnalysisStatus(row.status),
        error=row.error,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
