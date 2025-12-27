from __future__ import annotations


class AppError(Exception):
    """Base application error."""


class SettingsNotInitializedError(AppError):
    """Raised when app settings are missing from application state."""


class AuthError(AppError):
    """Raised for authentication and authorization failures."""
