"""Task Service FastAPI application."""
from contextlib import asynccontextmanager

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.api.tasks import router as tasks_router
from app.api.webhooks import router as webhooks_router
from app.core.db import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    yield
    await db.close()


def create_app() -> FastAPI:
    app = FastAPI(title="Task Scheduler Service", lifespan=lifespan)
    cors_origins = [
        o.strip()
        for o in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/ready")
    async def ready():
        try:
            await db.get_collection("tasks").find_one({}, {"_id": 1})
            return {"status": "ready", "mongodb": "ok"}
        except Exception as exc:
            logger.error(f"Task service readiness check failed: {exc}")
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "mongodb": "unavailable"},
            )

    app.include_router(tasks_router)
    app.include_router(webhooks_router)
    logger.info("Task service API ready")
    return app


app = create_app()
