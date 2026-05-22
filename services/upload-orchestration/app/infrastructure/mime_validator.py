"""Validacao de MIME real (magic numbers) com fallback se libmagic indisponivel."""
from __future__ import annotations

import structlog

log = structlog.get_logger(__name__)

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPG_MAGIC = (b"\xff\xd8\xff",)
_PDF_MAGIC = b"%PDF-"


def detect_real_mime(data: bytes) -> str:
    """Detecta o MIME real do conteudo. Tenta libmagic e cai num fallback baseado em bytes."""
    try:
        import magic  # type: ignore

        return magic.from_buffer(data, mime=True)
    except Exception as exc:
        log.warning("mime.libmagic_unavailable", error=str(exc))

    head = data[:16]
    if head.startswith(_PNG_MAGIC):
        return "image/png"
    if any(head.startswith(prefix) for prefix in _JPG_MAGIC):
        return "image/jpeg"
    if head.startswith(_PDF_MAGIC):
        return "application/pdf"
    return "application/octet-stream"
