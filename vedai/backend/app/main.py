"""AnantED backend — FastAPI application factory.

Security posture baked into the app object itself:
  - every non-2xx response is the error envelope with a requestId
  - request-id middleware + JSON logs (no tokens, no question text)
  - security headers on every response
  - CORS restricted to configured origins
  - Swagger/redoc disabled outside DEBUG-style local use is a deliberate
    non-goal for the hackathon: docs stay on because judges read them, but
    they expose no secrets — every route still authenticates.
"""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.errors import ApiError, RateLimitedError
from app.core.logging import configure_logging, get_logger
from app.api.routes import (
    assets, auth, enrollments, glossary, health, lectures,
    moments, notes, qa, status, students,
)

log = get_logger("anant_ed")


def _envelope(code: str, message: str, request_id: str) -> dict:
    return {"error": {"code": code, "message": message, "requestId": request_id}}


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)

    app = FastAPI(title="AnantED", version=settings.APP_VERSION)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        headers = {}
        if isinstance(exc, RateLimitedError):
            headers["Retry-After"] = str(exc.retry_after)
        if exc.status_code >= 500:
            log.error("api error", extra={"request_id": request_id, "code": exc.code})
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(exc.code, exc.message, request_id),
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        return JSONResponse(
            status_code=400,
            content=_envelope("VALIDATION_ERROR", "The request was malformed.", request_id),
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        # the message is generic on purpose: internals never leak to clients
        log.error("unhandled", extra={"request_id": request_id, "err": type(exc).__name__},
                  exc_info=True)
        return JSONResponse(
            status_code=500,
            content=_envelope("INTERNAL", "Something went wrong.", request_id),
        )

    api = "/api/v1"
    app.include_router(health.router, prefix=api)
    app.include_router(auth.router, prefix=api)
    app.include_router(lectures.router, prefix=api)
    app.include_router(status.router, prefix=api)
    app.include_router(moments.router, prefix=api)
    app.include_router(notes.router, prefix=api)
    app.include_router(glossary.router, prefix=api)
    app.include_router(qa.router, prefix=api)
    app.include_router(enrollments.router, prefix=api)
    app.include_router(students.router, prefix=api)
    app.include_router(assets.router, prefix=api)
    return app


app = create_app()
