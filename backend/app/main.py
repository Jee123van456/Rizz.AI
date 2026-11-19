
from fastapi import FastAPI
from datetime import datetime, timezone

app = FastAPI(
    title="Rizz.ai API",
    description="Enterprise AI Workforce & Talent Intelligence Platform",
    version="0.1.0",
)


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
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
