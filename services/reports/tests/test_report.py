"""Testa o dominio Report e o caso de uso GenerateReport."""
from __future__ import annotations

from uuid import UUID, uuid4

from fss_shared import (
    AIAnalysisResult,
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

    def save(self, report: Report) -> Report:
        self.store[str(report.analysis_id)] = report
        return report

    def get(self, analysis_id: UUID) -> Report | None:
        return self.store.get(str(analysis_id))


def _result_with_mixed_severities() -> AIAnalysisResult:
    return AIAnalysisResult(
        summary="ok",
        components=[Component(name="api", type="api")],
        risks=[
            Risk(title="r-baixa", severity=RiskSeverity.BAIXA, description="d"),
            Risk(title="r-critica", severity=RiskSeverity.CRITICA, description="d"),
            Risk(title="r-media", severity=RiskSeverity.MEDIA, description="d"),
        ],
        recommendations=[
            Recommendation(title="rec-baixa", description="d", priority=RiskSeverity.BAIXA),
            Recommendation(title="rec-alta", description="d", priority=RiskSeverity.ALTA),
        ],
    )


def test_relatorio_ordena_riscos_por_severidade_decrescente() -> None:
    r = Report.from_ai_result(uuid4(), _result_with_mixed_severities())
    titles = [risk.title for risk in r.risks]
    assert titles == ["r-critica", "r-media", "r-baixa"]


def test_generate_report_persiste_e_retorna_relatorio() -> None:
    repo = FakeRepo()
    aid = uuid4()
    out = GenerateReport(repository=repo).execute(aid, _result_with_mixed_severities())

    assert out.analysis_id == aid
    assert out.summary == "ok"
    assert repo.get(aid) is not None


def test_get_report_retorna_none_para_id_inexistente() -> None:
    repo = FakeRepo()
    assert GetReport(repository=repo).execute(uuid4()) is None
