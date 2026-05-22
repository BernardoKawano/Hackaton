"""Testes do detector de MIME (fallback baseado em magic bytes)."""
from __future__ import annotations

from app.infrastructure.mime_validator import detect_real_mime


def test_detecta_png_pelos_magic_bytes() -> None:
    raw = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
    assert detect_real_mime(raw) in {"image/png"}


def test_detecta_jpeg_pelos_magic_bytes() -> None:
    raw = b"\xff\xd8\xff\xe0" + b"\x00" * 16
    assert detect_real_mime(raw) in {"image/jpeg"}


def test_detecta_pdf_pelos_magic_bytes() -> None:
    raw = b"%PDF-1.4\n" + b"\x00" * 16
    assert detect_real_mime(raw) in {"application/pdf"}


def test_arquivo_desconhecido_retorna_octet_stream_ou_libmagic_decision() -> None:
    raw = b"this is just text"
    res = detect_real_mime(raw)
    assert res != ""
