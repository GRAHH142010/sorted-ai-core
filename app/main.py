"""FastAPI App Factory configuration.

Wires the v1 routers under the configured API_V1_STR prefix, registers
centralized domain-exception handlers, and installs a lifespan context
manager that calls init_db() on startup.
"""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.v1.bales import router as bales_router
from app.api.v1.recipes import router as recipes_router
from app.config import settings
from app.database import init_db
from app.services.exceptions import (
    BaleAlreadyAllocatedError,
    BaleNotFoundError,
    ClearinghouseError,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Application lifespan — initialize the database on startup."""
    await init_db()
    yield


# Build the FastAPI app instance at import time so the ASGI server
# (uvicorn/gunicorn) has a module-level `app` to point at.
app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Deterministic textile bale -> chemical recipe clearing engine.",
    lifespan=lifespan,
)


@app.exception_handler(BaleNotFoundError)
async def _bale_not_found_handler(_: Request, exc: BaleNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc), "bale_id": str(exc.bale_id)},
    )


@app.exception_handler(BaleAlreadyAllocatedError)
async def _bale_already_allocated_handler(
    _: Request, exc: BaleAlreadyAllocatedError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "detail": str(exc),
            "bale_id": str(exc.bale_id),
            "current_status": str(exc.current_status),
        },
    )


@app.exception_handler(ClearinghouseError)
async def _clearinghouse_fallback_handler(_: Request, exc: ClearinghouseError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


# Ensure the v1 routers are explicitly registered under the configured prefix.
app.include_router(bales_router, prefix=settings.API_V1_STR)
app.include_router(recipes_router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["System"])
async def health() -> dict:
    return {"status": "ok"}
