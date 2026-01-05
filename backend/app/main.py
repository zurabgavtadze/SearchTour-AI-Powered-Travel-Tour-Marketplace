from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.settings import get_settings
from app.services import sources as sources_svc
from app.services.geo_warmup import warm_city_country_cache

logger = logging.getLogger("searchtour.main")


def include_routers(app: FastAPI) -> None:
    from app.api.health import router as health_router
    from app.api.tours import router as tours_router
    from app.api.chat import router as chat_router

    app.include_router(health_router)
    app.include_router(tours_router)
    app.include_router(chat_router)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings

    # ---- Warmup on startup (runs once) ----
    if settings.geo_warm_cache_on_startup:
        try:
            tour_repo = await sources_svc.get_tour_repo(settings)
            tours = tour_repo.all()
            await warm_city_country_cache(settings=settings, tours=tours)
        except Exception as exc:
            logger.warning("geo_warmup_skipped err=%r", exc)

    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    async def root():
        return {"service": settings.app_name, "status": "ok"}

    include_routers(app)
    return app


app = create_app()
