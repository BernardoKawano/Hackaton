"""Schemas Pydantic compartilhados.

Este modulo centraliza os contratos publicos do sistema. Mudancas aqui afetam
todos os servicos, por isso versionar via `SCHEMA_VERSION` e tratar como API.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0.0"


class AnalysisStatus(str, Enum):
    """Estados possiveis de uma analise (alinhados ao PDF do hackathon)."""

    RECEBIDO = "RECEBIDO"
    EM_PROCESSAMENTO = "EM_PROCESSAMENTO"
    ANALISADO = "ANALISADO"
    ERRO = "ERRO"


class RiskSeverity(str, Enum):
    BAIXA = "BAIXA"
    MEDIA = "MEDIA"
    ALTA = "ALTA"
    CRITICA = "CRITICA"


# ---------- Resultado da IA ----------

class Component(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    type: str = Field(
        min_length=1,
        max_length=80,
        description="Categoria livre: ex. 'banco_de_dados', 'api', 'fila', 'frontend'.",
    )
    description: Optional[str] = Field(default=None, max_length=500)


class Risk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=160)
    severity: RiskSeverity
    description: str = Field(min_length=1, max_length=800)
    related_components: list[str] = Field(default_factory=list, max_length=20)


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=800)
    priority: RiskSeverity = RiskSeverity.MEDIA


class AIAnalysisResult(BaseModel):
    """Saida estrita esperada do provedor de IA. Eh o guardrail de saida."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=2000)
    components: list[Component] = Field(default_factory=list, max_length=100)
    risks: list[Risk] = Field(default_factory=list, max_length=50)
    recommendations: list[Recommendation] = Field(default_factory=list, max_length=50)
    schema_version: str = SCHEMA_VERSION


# ---------- DTOs publicos ----------

class AnalysisDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    status: AnalysisStatus
    filename: str
    content_type: str
    size_bytes: int
    created_at: datetime
    updated_at: datetime
    error: Optional[str] = None


class ReportDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_id: UUID
    summary: str
    components: list[Component]
    risks: list[Risk]
    recommendations: list[Recommendation]
    generated_at: datetime
    schema_version: str = SCHEMA_VERSION


# ---------- Eventos do RabbitMQ ----------

class AnalysisRequestedEvent(BaseModel):
    """Publicado pelo upload-orchestration apos persistir o arquivo."""

    model_config = ConfigDict(extra="forbid")

    analysis_id: UUID
    object_key: str = Field(description="Chave do diagrama no MinIO.")
    content_type: str
    filename: str
    schema_version: str = SCHEMA_VERSION


class AnalysisCompletedEvent(BaseModel):
    """Publicado pelo processing apos sucesso da IA."""

    model_config = ConfigDict(extra="forbid")

    analysis_id: UUID
    result: AIAnalysisResult
    schema_version: str = SCHEMA_VERSION


class AnalysisFailedEvent(BaseModel):
    """Publicado pelo processing quando a analise falha de forma definitiva."""

    model_config = ConfigDict(extra="forbid")

    analysis_id: UUID
    error_code: str
    error_message: str
    schema_version: str = SCHEMA_VERSION
