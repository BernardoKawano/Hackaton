# syntax=docker/dockerfile:1.6
# Build context = raiz do projeto (definido no docker-compose).
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 curl \
    && rm -rf /var/lib/apt/lists/*

COPY shared /tmp/shared
RUN pip install --upgrade pip && pip install /tmp/shared

COPY services/upload-orchestration/pyproject.toml /app/pyproject.toml
RUN pip install /app && pip install python-magic==0.4.27

COPY services/upload-orchestration/app /app/app
COPY services/upload-orchestration/alembic.ini /app/alembic.ini
COPY services/upload-orchestration/migrations /app/migrations

EXPOSE 8001

CMD ["uvicorn", "app.interface.main:app", "--host", "0.0.0.0", "--port", "8001"]
