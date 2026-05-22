"""Erros do dominio do processing."""


class ProcessingError(Exception):
    code = "INTERNAL_ERROR"

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        if code:
            self.code = code


class AIProviderError(ProcessingError):
    code = "AI_PROVIDER_ERROR"


class AIInvalidOutputError(ProcessingError):
    code = "AI_INVALID_OUTPUT"


class StorageError(ProcessingError):
    code = "STORAGE_UNAVAILABLE"
