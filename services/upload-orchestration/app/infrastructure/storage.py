"""Adapter MinIO para a porta ObjectStorage."""
from __future__ import annotations

import io
from typing import Optional

import structlog
from minio import Minio
from minio.error import S3Error

from app.config import get_settings

log = structlog.get_logger(__name__)


class MinioObjectStorage:
    def __init__(self, client: Optional[Minio] = None, bucket: Optional[str] = None) -> None:
        settings = get_settings()
        self._client = client or Minio(
            settings.minio_endpoint,
            access_key=settings.minio_root_user,
            secret_key=settings.minio_root_password,
            secure=settings.minio_secure,
        )
        self._bucket = bucket or settings.minio_bucket
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            if not self._client.bucket_exists(self._bucket):
                self._client.make_bucket(self._bucket)
                log.info("minio.bucket.created", bucket=self._bucket)
        except S3Error as exc:
            log.warning("minio.bucket.check_failed", error=str(exc))

    def put(self, object_key: str, data: bytes, content_type: str) -> None:
        try:
            self._client.put_object(
                bucket_name=self._bucket,
                object_name=object_key,
                data=io.BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
        except S3Error as exc:
            log.error("minio.put_failed", error=str(exc), object_key=object_key)
            raise

    def healthcheck(self) -> bool:
        try:
            self._client.bucket_exists(self._bucket)
            return True
        except Exception:
            return False
