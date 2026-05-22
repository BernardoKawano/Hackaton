# syntax=docker/dockerfile:1.6
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends poppler-utils curl \
    && rm -rf /var/lib/apt/lists/*

COPY shared /tmp/shared
RUN pip install --upgrade pip && pip install /tmp/shared

COPY services/processing/pyproject.toml /app/pyproject.toml
RUN pip install /app && pip install pdf2image==1.17.0

COPY services/processing/app /app/app
COPY services/processing/prompts /app/prompts

EXPOSE 8002

CMD ["python", "-m", "app.interface.main"]
