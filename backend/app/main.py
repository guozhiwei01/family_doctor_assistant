from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.v1 import capabilities_router, chat_router, user_router, rag_router
from backend.app.api.v1.rag_admin import admin_router as rag_admin_router
from backend.app.core.config import get_settings, load_env_file
from backend.app.core.database import init_db
from backend.app.core.exceptions import SettingsNotInitializedError
from backend.app.core.telemetry import add_request_tracing_middleware, instrument_fastapi_app, setup_telemetry
from backend.app.services.llm_client import create_llm_client

# Load repo-level .env if present (does not override existing environment vars).
load_env_file()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize shared resources (settings, clients, stores) and clean them up.
    Additional components (embedder, metrics, etc.) can be attached to app.state.
    """

    settings = getattr(app.state, "settings", None) or get_settings()
    app.state.settings = settings
    init_db(settings)
    if getattr(app.state, "llm_client", None) is None:
        app.state.llm_client = create_llm_client(settings)

    yield

    llm_client = getattr(app.state, "llm_client", None)
    close = getattr(llm_client, "aclose", None)
    if callable(close):
        await close()


def create_app() -> FastAPI:
    settings = get_settings()
    setup_telemetry(settings)

    application = FastAPI(
        title="Family Doctor Assistant API",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = settings

    @application.exception_handler(SettingsNotInitializedError)
    async def handle_settings_error(_request, _exc: SettingsNotInitializedError):
        return JSONResponse(status_code=500, content={"detail": "Settings not initialized"})

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(user_router, prefix="/api/v1")
    application.include_router(chat_router, prefix="/api/v1")
    application.include_router(capabilities_router, prefix="/api/v1")
    application.include_router(rag_router, prefix="/api/v1")
    application.include_router(rag_admin_router, prefix="/api/v1")  # Add tenant admin endpoints
    add_request_tracing_middleware(application, settings)
    instrument_fastapi_app(application, settings)
    return application


app = create_app()
