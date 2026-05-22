"""Contratos compartilhados entre os microsservicos do FIAP Secure Systems."""
from fss_shared.contracts import (
    AnalysisStatus,
    RiskSeverity,
    Component,
    Risk,
    Recommendation,
    AIAnalysisResult,
    AnalysisRequestedEvent,
    AnalysisCompletedEvent,
    AnalysisFailedEvent,
    AnalysisDTO,
    ReportDTO,
)

__all__ = [
    "AnalysisStatus",
    "RiskSeverity",
    "Component",
    "Risk",
    "Recommendation",
    "AIAnalysisResult",
    "AnalysisRequestedEvent",
    "AnalysisCompletedEvent",
    "AnalysisFailedEvent",
    "AnalysisDTO",
    "ReportDTO",
]
