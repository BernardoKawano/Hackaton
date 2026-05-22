"""Teste de integracao do fluxo Processing -> evento completed -> Report.

Exercita os 3 casos de uso (AnalyzeDiagram + GenerateReport seria em outro
servico, mas aqui validamos a cadeia in-process) usando o MockProvider real.
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from app.application.analyze_diagram import AnalyzeDiagram
from app.infrastructure.ai.mock_provider import MockAIProvider


class FakeSource:
    def fetch(self, object_key: str) -> tuple[bytes, str]:
        return b"\x89PNG\r\n\x1a\n payload binario simulado", "image/png"


class FakePublisher:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []

    async def publish(self, routing_key: str, payload: dict) -> None:
        self.events.append((routing_key, payload))


class FakeRepo:
    def __init__(self) -> None:
        self.success: list[dict] = []

    def save(self, analysis_id, result) -> None:  # noqa: ANN001
        self.success.append({"id": str(analysis_id), "result": result})

    def save_failure(self, analysis_id, code, msg) -> None:  # noqa: ANN001
        pass


@pytest.mark.asyncio
async def test_fluxo_completo_processing_com_mock_provider_publica_completed() -> None:
    pub = FakePublisher()
    repo = FakeRepo()
    uc = AnalyzeDiagram(
        source=FakeSource(),
        ai=MockAIProvider(),
        publisher=pub,
        repository=repo,
        max_retries=0,
    )
    aid = uuid4()

    await uc.execute(analysis_id=aid, object_key="diagrams/x", content_type="image/png")

    assert len(pub.events) == 1
    routing, payload = pub.events[0]
    assert routing == "analysis.completed"
    assert payload["analysis_id"] == str(aid)

    result = payload["result"]
    assert "summary" in result
    assert isinstance(result["components"], list) and len(result["components"]) >= 1
    assert isinstance(result["risks"], list) and len(result["risks"]) >= 1
    assert isinstance(result["recommendations"], list) and len(result["recommendations"]) >= 1

    # Verifica que o repo persistiu o resultado
    assert len(repo.success) == 1
    assert repo.success[0]["id"] == str(aid)
