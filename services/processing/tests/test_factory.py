"""Testa o factory do AI provider (sem depender de chamada real ao Gemini)."""
from __future__ import annotations

import pytest

from app.config import get_settings
from app.domain.errors import AIProviderError
from app.infrastructure.ai.factory import build_ai_provider
from app.infrastructure.ai.mock_provider import MockAIProvider


def test_default_eh_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "mock")
    get_settings.cache_clear()
    provider = build_ai_provider()
    assert isinstance(provider, MockAIProvider)


def test_gemini_sem_chave_levanta_erro(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(AIProviderError):
        build_ai_provider()
    # restaura
    monkeypatch.setenv("AI_PROVIDER", "mock")
    get_settings.cache_clear()
