from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.health import router as health_router
from app.config import settings
from app.database import AsyncSessionLocal, close_db_connections
from app.utils.logger import get_correlation_id, get_logger, set_correlation_id

logger = get_logger(__name__)

app = FastAPI(
    title="AI-Powered Autonomous File Transformation Platform",
    version="0.1.0",
    description="Phase 1 foundation layer for autonomous file transformation workflows.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    correlation_id = request.headers.get("x-correlation-id")
    set_correlation_id(correlation_id)
    response = await call_next(request)
    response.headers["x-correlation-id"] = get_correlation_id()
    return response


@app.on_event("startup")
async def startup() -> None:
    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))
    logger.info("Database connection verified on startup")


@app.on_event("shutdown")
async def shutdown() -> None:
    await close_db_connections()
    logger.info("Database connections closed")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "Unhandled application exception",
        extra={"path": request.url.path, "method": request.method, "correlation_id": get_correlation_id()},
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "correlation_id": get_correlation_id()},
    )
