"""Testes do dominio Analysis - cobrem regras puras (sem infra)."""
from __future__ import annotations

import pytest
from fss_shared import AnalysisStatus

from app.domain.analysis import (
    Analysis,
    FileTooLargeError,
    InvalidFileTypeError,
    InvalidStatusTransitionError,
)


class TestAnalysisCreate:
    def test_cria_analise_valida_para_png(self) -> None:
        a = Analysis.create(
            filename="diag.png",
            content_type="image/png",
            size_bytes=1024,
            max_size_bytes=10_000,
        )
        assert a.status == AnalysisStatus.RECEBIDO
        assert a.object_key.startswith("diagrams/")
        assert a.size_bytes == 1024

    def test_recusa_tipo_nao_permitido(self) -> None:
        with pytest.raises(InvalidFileTypeError):
            Analysis.create(
                filename="x.txt",
                content_type="text/plain",
                size_bytes=10,
                max_size_bytes=100,
            )

    def test_recusa_arquivo_vazio(self) -> None:
        with pytest.raises(InvalidFileTypeError):
            Analysis.create(
                filename="x.png",
                content_type="image/png",
                size_bytes=0,
                max_size_bytes=100,
            )

    def test_recusa_arquivo_acima_do_limite(self) -> None:
        with pytest.raises(FileTooLargeError):
            Analysis.create(
                filename="x.png",
                content_type="image/png",
                size_bytes=200,
                max_size_bytes=100,
            )


class TestStatusTransitions:
    def test_transicoes_validas(self) -> None:
        a = Analysis.create(
            filename="x.png", content_type="image/png", size_bytes=10, max_size_bytes=100
        )
        a.transition_to(AnalysisStatus.EM_PROCESSAMENTO)
        a.transition_to(AnalysisStatus.ANALISADO)
        assert a.status == AnalysisStatus.ANALISADO

    def test_transicao_para_erro_a_partir_de_recebido(self) -> None:
        a = Analysis.create(
            filename="x.png", content_type="image/png", size_bytes=10, max_size_bytes=100
        )
        a.transition_to(AnalysisStatus.ERRO, error="boom")
        assert a.status == AnalysisStatus.ERRO
        assert a.error == "boom"

    def test_transicao_invalida_lanca_erro(self) -> None:
        a = Analysis.create(
            filename="x.png", content_type="image/png", size_bytes=10, max_size_bytes=100
        )
        a.transition_to(AnalysisStatus.EM_PROCESSAMENTO)
        a.transition_to(AnalysisStatus.ANALISADO)
        with pytest.raises(InvalidStatusTransitionError):
            a.transition_to(AnalysisStatus.EM_PROCESSAMENTO)
