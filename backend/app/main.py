import logging
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api import ats, auth, dashboard, industrial, talent
from app.core.config import settings
from app.db.session import engine

app = FastAPI(
    title="Rizz.ai API",
    description="Enterprise AI Workforce & Talent Intelligence Platform",
    version="0.1.0",
)
logger = logging.getLogger("rizz.api")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
    return response


app.include_router(auth.router)
app.include_router(talent.router)
app.include_router(dashboard.router)
app.include_router(industrial.router)
app.include_router(ats.router)


@app.get("/")
def root():
    return {
        "project": "Rizz.ai",
        "message": "Enterprise AI Workforce & Talent Intelligence Platform",
        "status": "operational",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "rizz-ai-api",
        "timestamp": datetime.now(UTC).isoformat(),
    }
@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "status": "healthy"
        }

    except SQLAlchemyError:
        logger.exception("Database health check failed")
        return {
            "database": "disconnected",
            "status": "unavailable"
        }


@app.get("/ready")
def readiness_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready"}
    except SQLAlchemyError:
        logger.exception("Readiness check failed")
        raise HTTPException(status_code=503, detail="Service dependencies are unavailable")
