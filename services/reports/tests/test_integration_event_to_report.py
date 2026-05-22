"""Integracao: simula a chegada de analysis.completed e verifica o relatorio gerado."""
from __future__ import annotations

from uuid import UUID, uuid4

from fss_shared import (
    AIAnalysisResult,
    AnalysisCompletedEvent,
    Component,
    Recommendation,
    Risk,
    RiskSeverity,
)

from app.application.use_cases import GenerateReport, GetReport
from app.domain.report import Report


class FakeRepo:
    def __init__(self) -> None:
        self.store: dict[str, Report] = {}

    def save(self, r: Report) -> Report:
        self.store[str(r.analysis_id)] = r
        return r

    def get(self, aid: UUID) -> Report | None:
        return self.store.get(str(aid))


def test_evento_completed_vira_relatorio_com_riscos_ordenados() -> None:
    aid = uuid4()
    event = AnalysisCompletedEvent(
        analysis_id=aid,
        result=AIAnalysisResult(
            summary="Sistema com 3 servicos",
            components=[
                Component(name="Gateway", type="gateway"),
                Component(name="Pedidos", type="api"),
            ],
            risks=[
                Risk(title="r-baixa", severity=RiskSeverity.BAIXA, description="d"),
                Risk(title="r-critica", severity=RiskSeverity.CRITICA, description="d"),
            ],
            recommendations=[
                Recommendation(title="add cache", description="d", priority=RiskSeverity.MEDIA),
            ],
        ),
    )

    repo = FakeRepo()
    GenerateReport(repository=repo).execute(
        analysis_id=UUID(str(event.analysis_id)),
        ai_result=event.result,
    )

    saved = GetReport(repository=repo).execute(aid)
    assert saved is not None
    assert [r.title for r in saved.risks] == ["r-critica", "r-baixa"]
    assert len(saved.components) == 2
