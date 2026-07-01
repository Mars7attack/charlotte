from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from charlotte.api.routes_control import router as control_router
from charlotte.api.routes_health import router as health_router
from charlotte.api.routes_runs import router as runs_router
from charlotte.config.settings import get_settings
from charlotte.second_brain.store import SecondBrainStore


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    second_brain = SecondBrainStore(settings.second_brain_path)
    second_brain.boot()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Charlotte Orchestrator", version="0.1.0", lifespan=lifespan)
    app.include_router(health_router)
    app.include_router(runs_router)
    app.include_router(control_router)
    return app


app = create_app()
