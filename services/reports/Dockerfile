# syntax=docker/dockerfile:1.6
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY shared /tmp/shared
RUN pip install --upgrade pip && pip install /tmp/shared

COPY services/reports/pyproject.toml /app/pyproject.toml
RUN pip install /app

COPY services/reports/app /app/app

EXPOSE 8003

CMD ["python", "-m", "app.interface.main"]
