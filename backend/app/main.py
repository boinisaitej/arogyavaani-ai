"""
ArogyaVaani AI - FastAPI Main Application
Entry point for the backend server.
"""
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.rate_limit import RateLimitMiddleware
from app.database.session import init_db
from app.api.routes import router

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("arogyavaani")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Mode: {settings.resolved_mode.value}")
    logger.info(f"Gemini: {'✅ configured' if settings.has_gemini else '❌ not configured'}")
    logger.info(f"Sarvam AI: {'✅ configured' if settings.has_sarvam else '❌ not configured'}")
    logger.info(f"LiveKit: {'✅ configured' if settings.has_livekit else '❌ not configured'}")
    logger.info(f"Qdrant: {'✅ configured' if settings.has_qdrant else '❌ not configured'}")

    # Initialize database
    init_db()
    logger.info("✅ Database initialized")

    if settings.resolved_mode.value == "demo":
        logger.info("🎮 Running in DEMO MODE — All features work using local deterministic engine")

    yield

    # Shutdown
    logger.info("Shutting down ArogyaVaani AI")


app = FastAPI(
    title=settings.APP_NAME,
    description="Voice-first multilingual healthcare navigation assistant for rural India",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Rate Limiting & CORS
app.add_middleware(RateLimitMiddleware, max_requests=300, window_seconds=60)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "mode": settings.resolved_mode.value,
        "api_docs": "/api/docs",
        "health": "/api/health"
    }
