"""Rotas REST do upload-orchestration."""
from __future__ import annotations

from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fss_shared import AnalysisDTO

from app.application.use_cases import (
    GetAnalysisStatus,
    ListAnalyses,
    UploadDiagram,
)
from app.config import get_settings
from app.domain.analysis import (
    DomainError,
    FileTooLargeError,
    InvalidFileTypeError,
)
from app.infrastructure.mime_validator import detect_real_mime
from app.interface.dependencies import (
    get_list_use_case,
    get_status_use_case,
    get_upload_use_case,
)
from app.interface.schemas import analysis_to_dto

router = APIRouter()
log = structlog.get_logger(__name__)


@router.post("/analyses", status_code=status.HTTP_201_CREATED, response_model=AnalysisDTO)
async def create_analysis(
    file: UploadFile = File(...),
    use_case: UploadDiagram = Depends(get_upload_use_case),
) -> AnalysisDTO:
    settings = get_settings()
    raw = await file.read()

    if len(raw) == 0:
        raise HTTPException(status_code=400, detail={"code": "EMPTY_FILE", "message": "Arquivo vazio."})
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail={"code": "FILE_TOO_LARGE", "message": "Arquivo excede limite."},
        )

    real_mime = detect_real_mime(raw)
    try:
        analysis = await use_case.execute(
            filename=file.filename or "diagram",
            content_type=real_mime,
            data=raw,
        )
    except FileTooLargeError as exc:
        raise HTTPException(status_code=413, detail={"code": exc.code, "message": str(exc)}) from exc
    except InvalidFileTypeError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc)}) from exc
    except DomainError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc)}) from exc

    return analysis_to_dto(analysis)


@router.get("/analyses/{analysis_id}", response_model=AnalysisDTO)
def get_analysis(
    analysis_id: UUID,
    use_case: GetAnalysisStatus = Depends(get_status_use_case),
) -> AnalysisDTO:
    analysis = use_case.execute(analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Analise nao encontrada."})
    return analysis_to_dto(analysis)


@router.get("/analyses")
def list_analyses(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    use_case: ListAnalyses = Depends(get_list_use_case),
) -> dict:
    items, total = use_case.execute(limit=limit, offset=offset)
    return {
        "items": [analysis_to_dto(a).model_dump(mode="json") for a in items],
        "limit": limit,
        "offset": offset,
        "total": total,
    }
