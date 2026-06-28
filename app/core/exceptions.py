"""Domain exceptions.

The service layer is intentionally HTTP-agnostic: instead of raising
``fastapi.HTTPException`` it raises one of these semantic errors. A single
exception handler registered in :mod:`app.main` turns them into clean JSON HTTP
responses.

Benefits:

* Services can be unit-tested without any web framework in scope.
* The mapping "domain error -> HTTP status code" lives in exactly one place.
"""

from __future__ import annotations

from typing import Optional


class AppError(Exception):
    """Base class for all expected, client-facing errors.

    Each subclass fixes a ``status_code`` and a human-readable
    ``default_detail``. Raise with a custom message when useful::

        raise NotFoundError("Player 42 does not exist.")
    """

    status_code: int = 400
    default_detail: str = "Application error."

    def __init__(self, detail: Optional[str] = None) -> None:
        self.detail = detail or self.default_detail
        super().__init__(self.detail)


class BadRequestError(AppError):
    """The request was understood but is invalid (e.g. insufficient funds)."""

    status_code = 400
    default_detail = "Bad request."


class AuthenticationError(AppError):
    """Credentials are missing or invalid (HTTP 401)."""

    status_code = 401
    default_detail = "Could not validate credentials."


class PermissionDeniedError(AppError):
    """The caller is authenticated but not allowed to do this (HTTP 403)."""

    status_code = 403
    default_detail = "You do not have permission to perform this action."


class NotFoundError(AppError):
    """A referenced resource does not exist (HTTP 404)."""

    status_code = 404
    default_detail = "Resource not found."


class ConflictError(AppError):
    """The action conflicts with current state (e.g. duplicate email) (HTTP 409)."""

    status_code = 409
    default_detail = "Conflict with the current state of the resource."
