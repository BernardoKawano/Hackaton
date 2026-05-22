"""Cliente HTTP que encaminha chamadas para os servicos internos."""
from __future__ import annotations

from typing import Any

import httpx
import structlog

log = structlog.get_logger(__name__)


class ServiceClient:
    def __init__(self, base_url: str, timeout: float = 30.0) -> None:
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout)

    async def get(self, path: str) -> httpx.Response:
        return await self._client.get(path)

    async def post_multipart(
        self, path: str, file_field: str, filename: str, content: bytes, content_type: str
    ) -> httpx.Response:
        files: dict[str, Any] = {file_field: (filename, content, content_type)}
        return await self._client.post(path, files=files)

    async def aclose(self) -> None:
        await self._client.aclose()
