"""
FastAPI Main Application Entry Point.
Behavior-Aware Fake News Detection MVP
"""

import os
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from backend.api.models import ErrorResponse
from backend.api.routes import router as api_router
from backend.services import database, ml_predictor, heuristic, pattern_matcher, risk_scorer, explanation
from backend.utils.logger import setup_logging, get_logger

# Configuration
API_HOST = os.getenv('API_HOST', '0.0.0.0')
API_PORT = int(os.getenv('API_PORT', os.getenv('PORT', '8000')))

# Setup logging
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', 'logs/app.log')

setup_logging(log_level=LOG_LEVEL, log_file=LOG_FILE)
logger = get_logger(__name__)


# FastAPI app
app = FastAPI(
    title="Behavior-Aware Fake News Detection",
    description="API for detecting fake news and providing risk assessment at the moment of sharing.",
    version="1.0.0-mvp"
)

# CORS middleware (allow all for MVP)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/app", StaticFiles(directory=str(frontend_path), html=True), name="frontend")
    logger.info(f"✅ Frontend mounted at /app (serving from {frontend_path})")
else:
    logger.warning(f"⚠️ Frontend directory not found at {frontend_path}")


# Startup event: initialize all services
@app.on_event("startup")
async def startup_event():
    """
    Initialize services on application startup.
    """
    logger.info("=" * 60)
    logger.info("🚀 Starting Behavior-Aware Fake News Detection API")
    logger.info("=" * 60)

    # Initialize database
    db = database.get_database()
    db_connected = db.connect()
    if not db_connected:
        logger.error("❌ Failed to connect to database")
        # Continue anyway for now, but might fail on requests
    else:
        logger.info("✅ Database connected")

    # Initialize ML predictor
    logger.info("🤖 Loading ML model...")
    if not ml_predictor.get_ml_predictor().initialize():
        logger.warning("⚠️  ML model failed to load - running in fallback mode")

    # Initialize heuristic engine (will load config automatically)
    logger.info("🔍 Loading heuristic engine...")
    heur = heuristic.get_heuristic_engine()
    logger.info("✅ Heuristic engine ready")

    # Initialize pattern matcher
    logger.info("🔎 Loading pattern matcher...")
    pat = pattern_matcher.get_pattern_matcher()
    logger.info("✅ Pattern matcher ready")

    # Initialize risk scorer
    logger.info("📊 Initializing risk scorer...")
    rs = risk_scorer.get_risk_scorer()
    logger.info(f"   Weights: {rs.get_weights()}")
    logger.info("✅ Risk scorer ready")

    # Initialize explanation generator
    logger.info("📝 Initializing explanation generator...")
    exp = explanation.get_explanation_generator()
    logger.info("✅ Explanation generator ready")

    logger.info("=" * 60)
    if db_connected:
        logger.info("✅ All services initialized successfully")
    else:
        logger.info("✅ Core services initialized; running without database persistence")
    logger.info(f"🌐 API will be available at http://{API_HOST}:{API_PORT}")
    logger.info("=" * 60)


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """
    Clean up on shutdown.
    """
    logger.info("🔒 Shutting down...")
    db = database.get_database()
    db.close()
    logger.info("✅ Shutdown complete")


# Exception handlers
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """
    Handle all unhandled exceptions.
    """
    logger.error(f"❌ Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc) if str(exc) else None
        ).model_dump()
    )


# Include API routes
app.include_router(api_router, prefix="/api/v1", tags=["analysis"])


# Root endpoint
@app.get("/")
async def root():
    """
    Root endpoint - provides basic info and links.
    """
    return {
        "service": "Behavior-Aware Fake News Detection MVP",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "api_endpoints": {
            "analyze": "/api/v1/analyze",
            "feedback": "/api/v1/feedback",
            "health": "/api/v1/health"  # Actually /health is also available directly
        }
    }


# Health endpoint at root level too
@app.get("/health", tags=["health"])
async def health():
    """
    Simple health check.
    """
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}
