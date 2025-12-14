from fastapi import APIRouter

# WebSocket-related endpoints (e.g., chat) will be added here.
router = APIRouter(prefix="/ws", tags=["websocket"])
