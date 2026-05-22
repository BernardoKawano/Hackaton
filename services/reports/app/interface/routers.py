"""Rotas REST do servico Reports."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fss_shared import ReportDTO
from sqlalchemy.orm import Session

from app.application.use_cases import GetReport
from app.infrastructure.db import session_scope
from app.infrastructure.repositories import SqlReportRepository

router = APIRouter()


def get_session() -> Session:
    yield from session_scope()


def get_repository(s: Session = Depends(get_session)) -> SqlReportRepository:
    return SqlReportRepository(s)


@router.get("/reports/{analysis_id}", response_model=ReportDTO)
def get_report(analysis_id: UUID, repo: SqlReportRepository = Depends(get_repository)) -> ReportDTO:
    report = GetReport(repository=repo).execute(analysis_id)
    if report is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "REPORT_NOT_FOUND", "message": "Relatorio ainda nao disponivel."},
        )
    return ReportDTO(
        analysis_id=report.analysis_id,
        summary=report.summary,
        components=report.components,
        risks=report.risks,
        recommendations=report.recommendations,
        generated_at=report.generated_at,
    )
