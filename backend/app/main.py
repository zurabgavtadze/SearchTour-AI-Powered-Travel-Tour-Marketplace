from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from importlib import import_module
from typing import Final, Iterable, Optional, Type

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Settings compatibility:
# - your settings.py currently defines AppSettings + get_settings()
# - some of your older code imports Settings, so we support both
try:  # preferred if you later add "Settings = AppSettings"
    from app.settings import Settings, get_settings  # type: ignore
except Exception:  # current reality: AppSettings exists
    from app.settings import AppSettings as Settings, get_settings  # type: ignore


logger = logging.getLogger("searchtour.main")

X_REQUEST_ID: Final[str] = "x-request-id"


def _default_response_class() -> Type[JSONResponse]:
    """
    Use ORJSONResponse if orjson is installed (nice-to-have).
    Falls back to normal JSONResponse if not installed.
    """
    try:
        import orjson  # noqa: F401
        from fastapi.responses import ORJSONResponse

        return ORJSONResponse
    except Exception:
        return JSONResponse


def include_routers(app: FastAPI) -> None:
    """
    Wire API routers. Safe-import so the app can boot even if a router module
    isn't created yet (useful early in the project).
    """
    router_modules: Iterable[str] = (
        "app.api.health",
        "app.api.tours",
        "app.api.chat",
    )

    for mod_path in router_modules:
        try:
            mod = import_module(mod_path)
            router = getattr(mod, "router", None)
            if router is None:
                logger.warning("Router not found in %s (expected `router`)", mod_path)
                continue
            app.include_router(router)
            logger.info("Included router: %s", mod_path)
        except ModuleNotFoundError:
            # File not created yet -> don't crash during early development
            logger.warning("Router module missing (skipping): %s", mod_path)
        except Exception:
            logger.exception("Failed to include router: %s", mod_path)


def _setup_cors(app: FastAPI, settings: Settings) -> None:
    """
    CORS is required because Next.js runs on a different origin in dev.
    """
    # Support both: settings.cors_origins or settings.security.cors_origins
    origins: list[str] = []
    if hasattr(settings, "cors_origins"):
        origins = list(getattr(settings, "cors_origins") or [])
    elif hasattr(settings, "security") and hasattr(settings.security, "cors_origins"):
        origins = list(getattr(settings.security, "cors_origins") or [])

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[X_REQUEST_ID],
    )


def _setup_logging_from_settings(settings: Settings) -> None:
    """
    Keep this light: configure logging level centrally from settings.
    (If you add app/observability/logging.py later, you can call it here.)
    """
    level = logging.INFO
    if hasattr(settings, "obs") and hasattr(settings.obs, "log_level"):
        try:
            level = getattr(logging, str(settings.obs.log_level).upper(), logging.INFO)
        except Exception:
            level = logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup/shutdown lifecycle.
    - Load settings once
    - Optionally warm-load vector store (soft-fail)
    """
    settings = get_settings()
    app.state.settings = settings

    _setup_logging_from_settings(settings)

    # Optional warm-load of Chroma handle (don’t crash if not ready yet)
    try:
        rag_enabled = bool(getattr(getattr(settings, "rag", None), "enabled", False))
        if rag_enabled:
            from app.store.chroma import get_vectorstore  # lazy import

            try:
                # Some of your earlier drafts used flat settings; your current settings are nested.
                # We try both patterns safely.
                app.state.vectorstore = get_vectorstore(settings)
            except Exception:
                app.state.vectorstore = None
                logger.warning("Vector store warm-load failed (continuing without it).", exc_info=True)
    except Exception:
        logger.debug("RAG warm-load skipped.", exc_info=True)

    yield

    # shutdown: nothing required yet (Chroma is persistent), but hook is here for later


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=getattr(settings, "app_name", "SearchTour Backend"),
        debug=bool(getattr(settings, "debug", False)),
        default_response_class=_default_response_class(),
        lifespan=lifespan,
    )

    _setup_cors(app, settings)

    @app.middleware("http")
    async def request_id_and_timing(request: Request, call_next):
        rid = (request.headers.get(X_REQUEST_ID) or "").strip() or uuid.uuid4().hex
        request.state.request_id = rid

        t0 = time.perf_counter_ns()
        response = await call_next(request)
        dt_ms = (time.perf_counter_ns() - t0) / 1_000_000

        # Don’t overwrite if endpoint already set it
        response.headers.setdefault(X_REQUEST_ID, rid)
        response.headers.setdefault("Server-Timing", f"app;dur={dt_ms:.2f}")
        return response

    include_routers(app)
    return app


# Uvicorn entrypoint: `uvicorn app.main:app --reload --port 8000`
app = create_app()
