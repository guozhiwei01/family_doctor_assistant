from backend.app.core.config import Settings
from backend.app.core.database import init_db
from backend.app.repositories.chat_repository import ChatRepository
from backend.app.repositories.interfaces import ChatRepositoryProtocol, UserRepositoryProtocol
from backend.app.repositories.user_repository import UserRepository


def user_repository(settings: Settings) -> UserRepositoryProtocol:
    return UserRepository(settings)


def chat_repository(settings: Settings) -> ChatRepositoryProtocol:
    return ChatRepository(settings)


__all__ = [
    "ChatRepositoryProtocol",
    "UserRepositoryProtocol",
    "chat_repository",
    "init_db",
    "user_repository",
]
