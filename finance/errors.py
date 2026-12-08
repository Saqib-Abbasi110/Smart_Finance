"""Errors the services raise and the UI shows as friendly messages."""


class AppError(Exception):
    """Base class for every expected error."""


class ValidationError(AppError):
    """The input breaks a documented rule."""


class ConflictError(AppError):
    """The request clashes with data that already exists."""


class AuthError(AppError):
    """Login failed, or the token is missing, invalid, expired or revoked."""


class NotFoundError(AppError):
    """The record does not exist OR belongs to someone else.

    Both cases look the same on purpose, so an attacker cannot learn
    which record ids exist in another user's account.
    """
