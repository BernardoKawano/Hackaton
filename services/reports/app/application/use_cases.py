"""Casos de uso do servico de Reports."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import structlog
from fss_shared import AIAnalysisResult

from app.domain.report import Report, ReportRepository

log = structlog.get_logger(__name__)


@dataclass
class GenerateReport:
    repository: ReportRepository

    def execute(self, analysis_id: UUID, ai_result: AIAnalysisResult) -> Report:
        report = Report.from_ai_result(analysis_id, ai_result)
        saved = self.repository.save(report)
        log.info(
            "report.generated",
            analysis_id=str(analysis_id),
            risks=len(saved.risks),
            components=len(saved.components),
        )
        return saved


@dataclass
class GetReport:
    repository: ReportRepository

    def execute(self, analysis_id: UUID) -> Report | None:
        return self.repository.get(analysis_id)
