"""GeminiProvider - chama o Google Gemini com guardrails de saida (Pydantic)."""
from __future__ import annotations

import asyncio
import io
import json
from typing import Any

import structlog
from fss_shared import AIAnalysisResult
from pydantic import ValidationError

from app.config import get_settings
from app.domain.errors import AIInvalidOutputError, AIProviderError
from app.infrastructure.ai.prompts import ANALYZE_DIAGRAM_PROMPT_PT

log = structlog.get_logger(__name__)


def _strip_code_fences(text: str) -> str:
    """Remove cercas de codigo (```json ... ```) caso o modelo desobedeca."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        # Remove primeira linha (```json ou ```)
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[: -3]
    return cleaned.strip()


class GeminiAIProvider:
    """Implementacao real usando o google-generativeai (multimodal)."""

    def __init__(self) -> None:
        s = get_settings()
        if not s.gemini_api_key:
            raise AIProviderError("GEMINI_API_KEY ausente.", code="AI_PROVIDER_ERROR")

        try:
            import google.generativeai as genai  # type: ignore

            genai.configure(api_key=s.gemini_api_key)
            self._genai = genai
            self._model = genai.GenerativeModel(s.gemini_model)
            self._timeout = s.ai_timeout_seconds
        except Exception as exc:
            raise AIProviderError(f"Falha ao inicializar Gemini: {exc}") from exc

    async def analyze(self, image_bytes: bytes, content_type: str) -> AIAnalysisResult:
        # PDF -> primeira pagina como imagem (Gemini tambem aceita PDF, mas garantimos imagem)
        if content_type == "application/pdf":
            image_bytes, content_type = self._pdf_to_first_image(image_bytes)

        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(self._call_model, image_bytes, content_type),
                timeout=self._timeout,
            )
        except asyncio.TimeoutError as exc:
            raise AIProviderError("Timeout na chamada ao Gemini.") from exc
        except Exception as exc:
            raise AIProviderError(f"Erro do Gemini: {exc}") from exc

        text = getattr(response, "text", None)
        if not text:
            raise AIInvalidOutputError("Resposta da IA sem texto.")
        cleaned = _strip_code_fences(text)
        try:
            data: Any = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            log.warning("ai.invalid_json", sample=cleaned[:200])
            raise AIInvalidOutputError(f"JSON invalido: {exc}") from exc

        try:
            return AIAnalysisResult.model_validate(data)
        except ValidationError as exc:
            log.warning("ai.schema_validation_failed", errors=exc.errors())
            raise AIInvalidOutputError(f"Schema invalido: {exc}") from exc

    def _call_model(self, image_bytes: bytes, content_type: str) -> Any:
        return self._model.generate_content(
            [
                ANALYZE_DIAGRAM_PROMPT_PT,
                {"mime_type": content_type, "data": image_bytes},
            ],
            generation_config={
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
        )

    @staticmethod
    def _pdf_to_first_image(pdf_bytes: bytes) -> tuple[bytes, str]:
        try:
            from pdf2image import convert_from_bytes  # type: ignore

            images = convert_from_bytes(pdf_bytes, first_page=1, last_page=1, dpi=150)
            buf = io.BytesIO()
            images[0].save(buf, format="PNG")
            return buf.getvalue(), "image/png"
        except Exception as exc:
            raise AIProviderError(f"Falha ao converter PDF: {exc}") from exc
