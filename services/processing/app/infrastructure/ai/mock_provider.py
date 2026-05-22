"""Provider de IA falso para desenvolvimento e testes (sem custo, deterministico)."""
from __future__ import annotations

import hashlib

from fss_shared import (
    AIAnalysisResult,
    Component,
    Recommendation,
    Risk,
    RiskSeverity,
)


class MockAIProvider:
    """Resposta deterministica baseada em um hash do conteudo (estavel para o mesmo arquivo)."""

    async def analyze(self, image_bytes: bytes, content_type: str) -> AIAnalysisResult:
        digest = hashlib.sha256(image_bytes).hexdigest()[:8]
        return AIAnalysisResult(
            summary=(
                "Resposta gerada pelo provedor MOCK (modo desenvolvimento). "
                f"Identificador deterministico: {digest}. Tipo de arquivo: {content_type}."
            ),
            components=[
                Component(name="API Gateway", type="gateway", description="Ponto unico de entrada."),
                Component(name="Servico de Pedidos", type="api", description="Recebe pedidos REST."),
                Component(name="Banco Principal", type="banco_de_dados"),
                Component(name="Fila de Eventos", type="fila"),
            ],
            risks=[
                Risk(
                    title="Acoplamento sincrono entre servicos",
                    severity=RiskSeverity.MEDIA,
                    description=(
                        "Aparente dependencia sincrona entre os servicos pode "
                        "criar pontos unicos de falha."
                    ),
                    related_components=["Servico de Pedidos"],
                ),
                Risk(
                    title="Banco de dados sem replica",
                    severity=RiskSeverity.ALTA,
                    description="Nao foi observada replica/HA do banco principal.",
                    related_components=["Banco Principal"],
                ),
            ],
            recommendations=[
                Recommendation(
                    title="Adotar comunicacao assincrona via fila quando possivel",
                    description=(
                        "Reduzir acoplamento sincrono entre servicos usando o broker "
                        "ja existente para operacoes nao criticas em tempo real."
                    ),
                    priority=RiskSeverity.MEDIA,
                ),
                Recommendation(
                    title="Provisionar replica de leitura do banco",
                    description="Mitiga indisponibilidade e melhora performance de leitura.",
                    priority=RiskSeverity.ALTA,
                ),
            ],
        )
