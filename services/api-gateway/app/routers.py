"""Rotas do BFF: encaminha para os servicos internos com normalizacao de erro."""
from __future__ import annotations

from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile

from app.config import get_settings
from app.proxy import ServiceClient

log = structlog.get_logger(__name__)
router = APIRouter()


def get_upload_client(request: Request) -> ServiceClient:
    return request.app.state.upload_client  # type: ignore[no-any-return]


def get_reports_client(request: Request) -> ServiceClient:
    return request.app.state.reports_client  # type: ignore[no-any-return]


def _proxy_response(resp: Any) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text}


@router.post("/analyses", status_code=201)
async def create_analysis(
    file: UploadFile = File(...),
    upload: ServiceClient = Depends(get_upload_client),
) -> Any:
    settings = get_settings()
    raw = await file.read()
    if len(raw) == 0:
        raise HTTPException(400, detail={"code": "EMPTY_FILE", "message": "Arquivo vazio."})
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            413,
            detail={"code": "FILE_TOO_LARGE", "message": "Arquivo excede o limite."},
        )

    resp = await upload.post_multipart(
        "/analyses",
        file_field="file",
        filename=file.filename or "diagram",
        content=raw,
        content_type=file.content_type or "application/octet-stream",
    )
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=_proxy_response(resp))
    return _proxy_response(resp)


@router.get("/analyses/{analysis_id}")
async def get_analysis(
    analysis_id: UUID, upload: ServiceClient = Depends(get_upload_client)
) -> Any:
    resp = await upload.get(f"/analyses/{analysis_id}")
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=_proxy_response(resp))
    return _proxy_response(resp)


@router.get("/analyses")
async def list_analyses(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    upload: ServiceClient = Depends(get_upload_client),
) -> Any:
    resp = await upload.get(f"/analyses?limit={limit}&offset={offset}")
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=_proxy_response(resp))
    return _proxy_response(resp)


@router.get("/reports/{analysis_id}")
async def get_report(
    analysis_id: UUID, reports: ServiceClient = Depends(get_reports_client)
) -> Any:
    resp = await reports.get(f"/reports/{analysis_id}")
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=_proxy_response(resp))
    return _proxy_response(resp)
