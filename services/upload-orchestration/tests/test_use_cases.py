"""Testes dos casos de uso usando fakes para portas (sem infra)."""
from __future__ import annotations

from typing import Sequence
from uuid import UUID, uuid4

import pytest
from fss_shared import AnalysisStatus

from app.application.use_cases import GetAnalysisStatus, UpdateAnalysisStatus, UploadDiagram
from app.domain.analysis import Analysis


class FakeRepo:
    def __init__(self) -> None:
        self.store: dict[str, Analysis] = {}

    def save(self, analysis: Analysis) -> Analysis:
        self.store[str(analysis.id)] = analysis
        return analysis

    def get(self, analysis_id: UUID) -> Analysis | None:
        return self.store.get(str(analysis_id))

    def list(self, limit: int, offset: int) -> tuple[Sequence[Analysis], int]:
        items = list(self.store.values())[offset : offset + limit]
        return items, len(self.store)


class FakeStorage:
    def __init__(self) -> None:
        self.put_calls: list[tuple[str, int, str]] = []

    def put(self, object_key: str, data: bytes, content_type: str) -> None:
        self.put_calls.append((object_key, len(data), content_type))


class FakePublisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict]] = []

    async def publish(self, routing_key: str, payload: dict) -> None:
        self.published.append((routing_key, payload))


@pytest.mark.asyncio
async def test_upload_diagrama_persiste_publica_evento_e_grava_storage() -> None:
    repo, storage, pub = FakeRepo(), FakeStorage(), FakePublisher()
    uc = UploadDiagram(
        repository=repo, storage=storage, publisher=pub, max_upload_bytes=1_000
    )
    data = b"\x89PNG\r\n\x1a\n" + b"x" * 100
    a = await uc.execute(filename="d.png", content_type="image/png", data=data)

    assert a.status == AnalysisStatus.RECEBIDO
    assert len(storage.put_calls) == 1
    assert storage.put_calls[0][0] == a.object_key
    assert pub.published[0][0] == "analysis.requested"
    assert pub.published[0][1]["analysis_id"] == str(a.id)


def test_get_status_retorna_none_para_id_inexistente() -> None:
    uc = GetAnalysisStatus(repository=FakeRepo())
    assert uc.execute(uuid4()) is None


def test_update_status_para_analisado() -> None:
    repo = FakeRepo()
    a = Analysis.create(
        filename="x.png", content_type="image/png", size_bytes=10, max_size_bytes=100
    )
    a.transition_to(AnalysisStatus.EM_PROCESSAMENTO)
    repo.save(a)

    uc = UpdateAnalysisStatus(repository=repo)
    out = uc.execute(a.id, AnalysisStatus.ANALISADO)
    assert out is not None
    assert out.status == AnalysisStatus.ANALISADO
