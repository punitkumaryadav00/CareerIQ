"""CareerIQ FastAPI application entry point."""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    admin,
    applications,
    ats,
    auth,
    dashboard,
    health,
    interview,
    jobs,
    matching,
    profile,
    resume,
    roadmap,
    skills,
)
from app.core.config import get_settings
from app.core.exceptions import AppException, format_error_payload
from app.core.logging_config import configure_logging
from app.core.rate_limit import SlidingWindowRateLimiter
from app.database.mongo import db_manager
from app.database.seed import seed_demo_data

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(debug=settings.debug)
    settings.validate_production()
    if db_manager.db is None:
        db = db_manager.connect()
        if settings.seed_demo_data:
            seed_demo_data(db)
    logger.info("CareerIQ API started (env=%s, db=%s).", settings.app_env, db_manager.backend_mode)
    yield
    if settings.app_env.lower() != "test":
        db_manager.disconnect()
    logger.info("CareerIQ API shut down.")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="CareerIQ API",
        version="1.0.0",
        description="AI-Powered Career Intelligence, ATS Scoring, Semantic Job Matching & Interview Prep API.",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Rate Limiting + Security Headers + Request Timing
    limiter = SlidingWindowRateLimiter(
        max_requests=settings.rate_limit_requests_per_minute, window_seconds=60
    )

    @app.middleware("http")
    async def security_and_rate_limit_middleware(request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        if not request.url.path.endswith("/health") and settings.app_env.lower() != "test":
            allowed, retry_after = limiter.allow(client_ip)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content=format_error_payload("RATE_LIMIT_EXCEEDED", "Too many requests. Please try again shortly."),
                    headers={"Retry-After": str(retry_after)},
                )
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    # Standardized Error Handlers
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content=format_error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        sanitized_errors = [
            {
                "loc": list(err.get("loc", [])),
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        friendly_message = sanitized_errors[0]["msg"] if sanitized_errors else "Invalid request payload."
        return JSONResponse(
            status_code=422,
            content=format_error_payload(
                "VALIDATION_ERROR",
                friendly_message,
                {"fields": sanitized_errors},
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=format_error_payload(
                "INTERNAL_ERROR",
                "An unexpected server error occurred. Please try again.",
            ),
        )

    # Mount API routers
    prefix = settings.api_prefix
    for r in (
        health.router,
        auth.router,
        profile.router,
        resume.router,
        ats.router,
        jobs.router,
        matching.router,
        skills.router,
        roadmap.router,
        interview.router,
        applications.router,
        dashboard.router,
        admin.router,
    ):
        app.include_router(r, prefix=prefix)

    @app.get("/")
    def root():
        return {
            "name": "CareerIQ API",
            "version": "1.0.0",
            "docs": "/docs",
            "health": f"{prefix}/health",
        }

    return app


app = create_app()
