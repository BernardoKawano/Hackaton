"""Testa o caso de uso AnalyzeDiagram com fakes (sem MinIO/Rabbit reais)."""
from __future__ import annotations

from uuid import uuid4

import pytest
from fss_shared import AIAnalysisResult, Component, Recommendation, Risk, RiskSeverity

from app.application.analyze_diagram import AnalyzeDiagram
from app.domain.errors import AIInvalidOutputError, AIProviderError, StorageError


class FakeSource:
    def __init__(self, raise_exc: Exception | None = None) -> None:
        self._raise = raise_exc

    def fetch(self, object_key: str) -> tuple[bytes, str]:
        if self._raise:
            raise self._raise
        return b"\x89PNG\r\n\x1a\n", "image/png"


class FakeAI:
    def __init__(self, behavior: str = "ok", switch_to_ok_on: int | None = None) -> None:
        self.behavior = behavior
        self.calls = 0
        self._switch = switch_to_ok_on

    async def analyze(self, image_bytes: bytes, content_type: str) -> AIAnalysisResult:
        self.calls += 1
        if self._switch is not None and self.calls >= self._switch:
            return _ok_result()
        if self.behavior == "ok":
            return _ok_result()
        if self.behavior == "invalid":
            raise AIInvalidOutputError("schema fail")
        if self.behavior == "provider_err":
            raise AIProviderError("network down")
        raise RuntimeError("unknown behavior")


class FakePublisher:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []

    async def publish(self, routing_key: str, payload: dict) -> None:
        self.events.append((routing_key, payload))


class FakeRepo:
    def __init__(self) -> None:
        self.success: list[tuple[str, AIAnalysisResult]] = []
        self.failures: list[tuple[str, str, str]] = []

    def save(self, analysis_id, result) -> None:  # noqa: ANN001
        self.success.append((str(analysis_id), result))

    def save_failure(self, analysis_id, code, msg) -> None:  # noqa: ANN001
        self.failures.append((str(analysis_id), code, msg))


def _ok_result() -> AIAnalysisResult:
    return AIAnalysisResult(
        summary="ok",
        components=[Component(name="api", type="api")],
        risks=[Risk(title="r", severity=RiskSeverity.BAIXA, description="d")],
        recommendations=[Recommendation(title="r", description="d")],
    )


@pytest.mark.asyncio
async def test_caminho_feliz_publica_completed_e_persiste() -> None:
    pub = FakePublisher()
    repo = FakeRepo()
    uc = AnalyzeDiagram(
        source=FakeSource(), ai=FakeAI("ok"), publisher=pub, repository=repo, max_retries=0
    )
    aid = uuid4()
    await uc.execute(analysis_id=aid, object_key="diagrams/x", content_type="image/png")

    assert pub.events[0][0] == "analysis.completed"
    assert pub.events[0][1]["analysis_id"] == str(aid)
    assert len(repo.success) == 1
    assert not repo.failures


@pytest.mark.asyncio
async def test_falha_de_storage_publica_failed_imediatamente() -> None:
    pub, repo = FakePublisher(), FakeRepo()
    uc = AnalyzeDiagram(
        source=FakeSource(raise_exc=StorageError("nope")),
        ai=FakeAI("ok"),
        publisher=pub,
        repository=repo,
    )
    await uc.execute(analysis_id=uuid4(), object_key="x", content_type="image/png")

    assert pub.events[0][0] == "analysis.failed"
    assert pub.events[0][1]["error_code"] == "STORAGE_UNAVAILABLE"


@pytest.mark.asyncio
async def test_retry_em_invalid_output_e_sucesso_no_retry() -> None:
    pub, repo = FakePublisher(), FakeRepo()
    ai = FakeAI("invalid", switch_to_ok_on=2)
    uc = AnalyzeDiagram(
        source=FakeSource(), ai=ai, publisher=pub, repository=repo, max_retries=1
    )
    await uc.execute(analysis_id=uuid4(), object_key="x", content_type="image/png")

    assert ai.calls == 2
    assert pub.events[0][0] == "analysis.completed"


@pytest.mark.asyncio
async def test_esgota_retries_publica_failed() -> None:
    pub, repo = FakePublisher(), FakeRepo()
    ai = FakeAI("invalid")
    uc = AnalyzeDiagram(
        source=FakeSource(), ai=ai, publisher=pub, repository=repo, max_retries=1
    )
    await uc.execute(analysis_id=uuid4(), object_key="x", content_type="image/png")

    assert ai.calls == 2
    assert pub.events[0][0] == "analysis.failed"
    assert pub.events[0][1]["error_code"] == "AI_INVALID_OUTPUT"
