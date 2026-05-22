"""Testes do gateway com mocks dos servicos internos via respx.

Usar `with TestClient(app)` eh essencial para o lifespan inicializar `app.state.*`.
"""
from __future__ import annotations

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


@pytest.fixture()
def client():  # noqa: ANN201
    with TestClient(app) as c:
        yield c


def test_health_quando_servicos_internos_falham_marca_degraded(client: TestClient) -> None:
    s = get_settings()
    with respx.mock(assert_all_called=False) as mock:
        mock.get(f"{s.upload_service_url}/health").mock(return_value=httpx.Response(500))
        mock.get(f"{s.reports_service_url}/health").mock(return_value=httpx.Response(500))
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "degraded"


def test_get_analysis_encaminha_para_upload(client: TestClient) -> None:
    s = get_settings()
    aid = "11111111-1111-1111-1111-111111111111"
    body = {
        "id": aid,
        "status": "RECEBIDO",
        "filename": "x.png",
        "content_type": "image/png",
        "size_bytes": 10,
        "created_at": "2026-05-04T10:00:00Z",
        "updated_at": "2026-05-04T10:00:00Z",
        "error": None,
    }
    with respx.mock(assert_all_called=True) as mock:
        mock.get(f"{s.upload_service_url}/analyses/{aid}").mock(
            return_value=httpx.Response(200, json=body)
        )
        r = client.get(f"/analyses/{aid}")
        assert r.status_code == 200
        assert r.json()["status"] == "RECEBIDO"


def test_post_analyses_recusa_arquivo_vazio(client: TestClient) -> None:
    r = client.post("/analyses", files={"file": ("x.png", b"", "image/png")})
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "EMPTY_FILE"


def test_post_analyses_encaminha_para_upload(client: TestClient) -> None:
    s = get_settings()
    body = {
        "id": "22222222-2222-2222-2222-222222222222",
        "status": "RECEBIDO",
        "filename": "x.png",
        "content_type": "image/png",
        "size_bytes": 9,
        "created_at": "2026-05-04T10:00:00Z",
        "updated_at": "2026-05-04T10:00:00Z",
        "error": None,
    }
    with respx.mock(assert_all_called=True) as mock:
        mock.post(f"{s.upload_service_url}/analyses").mock(
            return_value=httpx.Response(201, json=body)
        )
        r = client.post(
            "/analyses",
            files={"file": ("x.png", b"\x89PNG\r\n\x1a\n12", "image/png")},
        )
        assert r.status_code == 201
        assert r.json()["id"] == body["id"]


def test_get_report_encaminha_para_reports(client: TestClient) -> None:
    s = get_settings()
    aid = "33333333-3333-3333-3333-333333333333"
    body = {
        "analysis_id": aid,
        "summary": "ok",
        "components": [],
        "risks": [],
        "recommendations": [],
        "generated_at": "2026-05-04T10:00:00Z",
        "schema_version": "1.0.0",
    }
    with respx.mock(assert_all_called=True) as mock:
        mock.get(f"{s.reports_service_url}/reports/{aid}").mock(
            return_value=httpx.Response(200, json=body)
        )
        r = client.get(f"/reports/{aid}")
        assert r.status_code == 200
        assert r.json()["analysis_id"] == aid
