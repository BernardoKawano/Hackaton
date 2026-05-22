"""Factory que escolhe o provider conforme env var AI_PROVIDER."""
from __future__ import annotations

import structlog

from app.config import get_settings
from app.domain.ports import AIProvider
from app.infrastructure.ai.mock_provider import MockAIProvider

log = structlog.get_logger(__name__)


def build_ai_provider() -> AIProvider:
    s = get_settings()
    name = s.ai_provider.lower()
    if name == "gemini":
        from app.infrastructure.ai.gemini_provider import GeminiAIProvider

        log.info("ai.provider.selected", provider="gemini", model=s.gemini_model)
        return GeminiAIProvider()
    log.info("ai.provider.selected", provider="mock")
    return MockAIProvider()
