"""Garante que o MockAIProvider entrega saida valida e estavel."""
from __future__ import annotations

import pytest
from fss_shared import AIAnalysisResult

from app.infrastructure.ai.mock_provider import MockAIProvider


@pytest.mark.asyncio
async def test_mock_retorna_resultado_valido() -> None:
    provider = MockAIProvider()
    result = await provider.analyze(b"hello world", "image/png")
    assert isinstance(result, AIAnalysisResult)
    assert result.summary
    assert len(result.components) >= 1
    assert len(result.risks) >= 1
    assert len(result.recommendations) >= 1


@pytest.mark.asyncio
async def test_mock_eh_deterministico_para_mesmo_input() -> None:
    provider = MockAIProvider()
    a = await provider.analyze(b"same-bytes", "image/png")
    b = await provider.analyze(b"same-bytes", "image/png")
    assert a.summary == b.summary
