"""Implementacao da porta ProcessingResultRepository."""
from __future__ import annotations

from uuid import UUID

from fss_shared import AIAnalysisResult

from app.infrastructure.db import ProcessingResultRow, SessionLocal


class SqlProcessingResultRepository:
    def save(self, analysis_id: UUID, result: AIAnalysisResult) -> None:
        with SessionLocal() as s:
            row = s.get(ProcessingResultRow, str(analysis_id))
            if row is None:
                row = ProcessingResultRow(analysis_id=str(analysis_id))
                s.add(row)
            row.status = "SUCCESS"
            row.result_json = result.model_dump(mode="json")
            row.error_code = None
            row.error_message = None
            s.commit()

    def save_failure(self, analysis_id: UUID, error_code: str, error_message: str) -> None:
        with SessionLocal() as s:
            row = s.get(ProcessingResultRow, str(analysis_id))
            if row is None:
                row = ProcessingResultRow(analysis_id=str(analysis_id))
                s.add(row)
            row.status = "FAILURE"
            row.error_code = error_code
            row.error_message = error_message[:500]
            s.commit()
