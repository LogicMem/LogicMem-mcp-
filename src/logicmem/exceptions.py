"""
LogicMem exceptions
===================

Every error the SDK raises is a subclass of :class:`LogicMemError`.
"""

from __future__ import annotations


class LogicMemError(Exception):
    """Base exception for all LogicMem errors."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AuthenticationError(LogicMemError):
    """The API key is missing, invalid or revoked (HTTP 401)."""


class PermissionDeniedError(LogicMemError):
    """The key is valid but may not do this (HTTP 403).

    Two common causes: the request sent a ``client_id`` that is not the
    workspace the key belongs to (leave ``client_id`` out; the server uses
    the key's own workspace), or the endpoint is not available to this key.
    """


class MemoryNotFoundError(LogicMemError):
    """The requested resource does not exist (HTTP 404)."""


class RateLimitError(LogicMemError):
    """Too many requests (HTTP 429). Wait and retry."""


class ServerError(LogicMemError):
    """The LogicMem server returned a 5xx error."""


class ValidationError(LogicMemError):
    """The request was rejected as invalid (HTTP 400 or 422), or the SDK
    was called with bad arguments."""


class NetworkError(LogicMemError):
    """A network-level failure: timeout, DNS, refused connection."""
