"""Dominio Report - regra pura de montagem de relatorio a partir do AIAnalysisResult."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID

from fss_shared import AIAnalysisResult, Component, Recommendation, Risk


@dataclass
class Report:
    analysis_id: UUID
    summary: str
    components: list[Component]
    risks: list[Risk]
    recommendations: list[Recommendation]
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_ai_result(cls, analysis_id: UUID, result: AIAnalysisResult) -> "Report":
        # Ordenacao por severidade (CRITICA -> BAIXA) para destaque do que importa primeiro.
        order = {"CRITICA": 0, "ALTA": 1, "MEDIA": 2, "BAIXA": 3}
        sorted_risks = sorted(result.risks, key=lambda r: order.get(r.severity.value, 99))
        sorted_recs = sorted(
            result.recommendations, key=lambda r: order.get(r.priority.value, 99)
        )
        return cls(
            analysis_id=analysis_id,
            summary=result.summary,
            components=list(result.components),
            risks=sorted_risks,
            recommendations=sorted_recs,
        )


from typing import Protocol  # noqa: E402


class ReportRepository(Protocol):
    def save(self, report: Report) -> Report: ...
    def get(self, analysis_id: UUID) -> Report | None: ...
