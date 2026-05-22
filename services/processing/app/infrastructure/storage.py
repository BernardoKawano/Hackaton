"""DiagramSource sobre MinIO."""
from __future__ import annotations

import structlog
from minio import Minio
from minio.error import S3Error

from app.config import get_settings
from app.domain.errors import StorageError

log = structlog.get_logger(__name__)


class MinioDiagramSource:
    def __init__(self) -> None:
        s = get_settings()
        self._client = Minio(
            s.minio_endpoint,
            access_key=s.minio_root_user,
            secret_key=s.minio_root_password,
            secure=s.minio_secure,
        )
        self._bucket = s.minio_bucket

    def fetch(self, object_key: str) -> tuple[bytes, str]:
        try:
            resp = self._client.get_object(self._bucket, object_key)
            try:
                content_type = resp.headers.get("Content-Type", "application/octet-stream")
                return resp.read(), content_type
            finally:
                resp.close()
                resp.release_conn()
        except S3Error as exc:
            log.error("storage.fetch_failed", error=str(exc), object_key=object_key)
            raise StorageError(f"Falha ao buscar diagrama: {exc}") from exc
