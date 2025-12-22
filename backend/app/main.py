from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.middleware.request_id import RequestIdMiddleware
from app.routers import auth, capabilities, chat, kb, ws
from app.services.llm_client import create_llm_client
from app.services.db import init_db
from app.services.env_loader import load_env_file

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
    application = FastAPI(
        title="Family Doctor Assistant API",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestIdMiddleware)
    application.include_router(auth.router, prefix="/api/v1")
    application.include_router(chat.router, prefix="/api/v1")
    application.include_router(capabilities.router, prefix="/api/v1")
    application.include_router(kb.router, prefix="/api/v1")
    application.include_router(ws.router)
    return application


app = create_app()
