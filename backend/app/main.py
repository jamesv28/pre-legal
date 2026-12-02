import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import Settings, load_settings
from app.db import init_db
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router

logger = logging.getLogger("prelegal")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # Fresh database on every start, as required for the temporary V1 database.
        init_db(settings.database_path)
        yield

    app = FastAPI(title="Prelegal", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings

    app.include_router(health_router, prefix="/api")
    app.include_router(auth_router, prefix="/api/auth")

    # Registered last so that /api/* routes take precedence over the static frontend.
    if settings.static_dir and settings.static_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="frontend")
    else:
        logger.warning("Frontend build not found at %s; serving API only", settings.static_dir)

    return app


app = create_app()
