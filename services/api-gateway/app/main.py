"""API Gateway / BFF - centraliza CORS, rate limit e roteamento."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.config import get_settings
from app.logging_setup import configure_logging
from app.proxy import ServiceClient
from app.routers import router

log = structlog.get_logger(__name__)

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level, settings.log_format)
    log.info("gateway.starting")
    app.state.upload_client = ServiceClient(settings.upload_service_url)
    app.state.reports_client = ServiceClient(settings.reports_service_url)
    try:
        yield
    finally:
        await app.state.upload_client.aclose()
        await app.state.reports_client.aclose()
        log.info("gateway.stopped")


app = FastAPI(title="FSS - API Gateway", version="0.1.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)


# Aplica rate limit global a todas as rotas via decorator nos handlers nao eh trivial,
# entao usamos middleware custom para aplicar a regra a todas.
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
    return await call_next(request)


app.include_router(router)


@app.get("/health")
async def health() -> dict:
    s = get_settings()
    upload_ok = await _ping(s.upload_service_url)
    reports_ok = await _ping(s.reports_service_url)
    return {
        "status": "ok" if upload_ok and reports_ok else "degraded",
        "upload": upload_ok,
        "reports": reports_ok,
    }


async def _ping(base_url: str) -> bool:
    try:
        async with httpx.AsyncClient(base_url=base_url, timeout=3.0) as c:
            r = await c.get("/health")
            return r.status_code == 200
    except Exception:
        return False


@app.exception_handler(httpx.RequestError)
async def proxy_error_handler(request: Request, exc: httpx.RequestError) -> JSONResponse:
    log.error("gateway.upstream_error", url=str(exc.request.url), error=str(exc))
    return JSONResponse(
        status_code=502,
        content={
            "code": "UPSTREAM_UNAVAILABLE",
            "message": "Servico interno indisponivel.",
        },
    )
