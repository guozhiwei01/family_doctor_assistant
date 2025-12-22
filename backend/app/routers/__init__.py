from app.routers.auth import router as auth_router
from app.routers.capabilities import router as capabilities_router
from app.routers.chat import router as chat_router
from app.routers.kb import router as kb_router
from app.routers.ws import router as ws_router

__all__ = [
    "auth_router",
    "capabilities_router",
    "chat_router",
    "kb_router",
    "ws_router",
]
