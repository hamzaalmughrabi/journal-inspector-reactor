"""
api/main.py — FastAPI application entrypoint.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from researcher_eval.config import settings

logger = logging.getLogger(__name__)


# ── Startup / Shutdown ────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup tasks → serve → shutdown."""
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")

    # Create database tables
    try:
        from researcher_eval.db.database import create_all_tables
        await create_all_tables()
        logger.info("Database tables verified/created.")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

    # Pre-load SJR journal database into memory
    try:
        from researcher_eval.agents.agent2_collector import get_sjr_db
        sjr = get_sjr_db()
        logger.info("SJR journal database pre-loaded.")
    except Exception as e:
        logger.warning(f"SJR DB pre-load warning: {e}")

    # Ensure reports directory exists
    settings.reports_dir_path

    yield

    # Shutdown cleanup
    logger.info("Application shutting down.")
    try:
        from researcher_eval.db.database import engine
        await engine.dispose()
    except Exception:
        pass


# ── Application ───────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Production-ready academic researcher evaluation system using Scopus API. "
        "Evaluates researchers on h-index, citations, publications, Q1/Q2 ratio, "
        "productivity trend, and collaboration metrics."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
from researcher_eval.api.routers import jobs, researchers, reports

app.include_router(jobs.router)
app.include_router(researchers.router)
app.include_router(reports.router)


# ── Root ──────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {
        "system": settings.app_name,
        "version": settings.app_version,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    """Health check endpoint."""
    checks = {}

    # DB check
    try:
        from researcher_eval.db.database import engine
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as e:
        checks["database"] = f"error: {e}"

    # Redis check
    try:
        from researcher_eval.core.cache import get_redis
        r = await get_redis()
        await r.ping()
        checks["redis"] = "ok"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    # Scopus keys check
    checks["scopus_keys"] = f"{len(settings.scopus_keys)} key(s) loaded"

    overall = "healthy" if all("error" not in str(v) for v in checks.values()) else "degraded"
    return {"status": overall, "checks": checks}


# ── Global Exception Handler ──────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Check logs for details."},
    )
