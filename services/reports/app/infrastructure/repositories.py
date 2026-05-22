"""Adapter SQLAlchemy para a porta ReportRepository."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fss_shared import Component, Recommendation, Risk
from sqlalchemy.orm import Session

from app.domain.report import Report
from app.infrastructure.db import ReportRow


class SqlReportRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def save(self, report: Report) -> Report:
        row = self._s.get(ReportRow, str(report.analysis_id))
        if row is None:
            row = ReportRow(analysis_id=str(report.analysis_id))
            self._s.add(row)
        row.summary = report.summary
        row.components = [c.model_dump(mode="json") for c in report.components]
        row.risks = [r.model_dump(mode="json") for r in report.risks]
        row.recommendations = [r.model_dump(mode="json") for r in report.recommendations]
        row.generated_at = report.generated_at
        self._s.flush()
        return report

    def get(self, analysis_id: UUID) -> Report | None:
        row = self._s.get(ReportRow, str(analysis_id))
        if row is None:
            return None
        return Report(
            analysis_id=UUID(row.analysis_id),
            summary=row.summary,
            components=[Component.model_validate(c) for c in (row.components or [])],
            risks=[Risk.model_validate(r) for r in (row.risks or [])],
            recommendations=[
                Recommendation.model_validate(r) for r in (row.recommendations or [])
            ],
            generated_at=row.generated_at if isinstance(row.generated_at, datetime)
            else datetime.fromisoformat(str(row.generated_at)),
        )
