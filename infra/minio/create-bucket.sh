#!/usr/bin/env sh
# Cria o bucket inicial no MinIO. Roda como container one-shot apos o MinIO subir.
set -eu

echo "Aguardando MinIO em http://${MINIO_ENDPOINT:-minio:9000}..."
until mc alias set local "http://${MINIO_ENDPOINT:-minio:9000}" "${MINIO_ROOT_USER}" "${MINIO_ROOT_PASSWORD}" >/dev/null 2>&1; do
  sleep 2
done

if mc ls "local/${MINIO_BUCKET}" >/dev/null 2>&1; then
  echo "Bucket ${MINIO_BUCKET} ja existe."
else
  echo "Criando bucket ${MINIO_BUCKET}..."
  mc mb "local/${MINIO_BUCKET}"
  mc anonymous set none "local/${MINIO_BUCKET}"
  echo "Bucket criado."
fi
