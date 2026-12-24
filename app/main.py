"""TradeGuard API entry point."""

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.database import engine
from app.beacon.api import router as beacon_router
from app.demo_api import router as demo_router

app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(demo_router)
app.include_router(beacon_router)


@app.get("/live", tags=["health"])
def liveness_check() -> dict[str, str]:
    """Report whether the API process is responding."""
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def readiness_check() -> dict[str, str]:
    """Report whether the API can reach PostgreSQL."""
    return health_check()


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Report API and PostgreSQL readiness without exposing connection details."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    return {"status": "ok", "database": "ok"}

