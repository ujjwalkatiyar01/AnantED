"""The error envelope.

Every non-2xx response, without exception:
    { "error": { "code": "...", "message": "...", "requestId": "uuid" } }

Rule from 06-API-CONTRACT: a student requesting a lecture they cannot access
gets 404, never 403 — 403 confirms the lecture exists, which leaks class
structure. Raise NotFoundError for both cases.
"""

from __future__ import annotations


class ApiError(Exception):
    status_code = 500
    code = "INTERNAL"

    def __init__(self, message: str = "", *, code: str | None = None) -> None:
        self.message = message or self.default_message()
        if code:
            self.code = code
        super().__init__(self.message)

    def default_message(self) -> str:
        return "Something went wrong."


class ValidationApiError(ApiError):
    status_code = 400
    code = "VALIDATION_ERROR"

    def default_message(self) -> str:
        return "The request was malformed."


class UnauthenticatedError(ApiError):
    status_code = 401
    code = "UNAUTHENTICATED"

    def default_message(self) -> str:
        return "Missing, expired or malformed token."


class ForbiddenError(ApiError):
    """Wrong role on an endpoint whose existence is not secret (e.g. a student
    calling POST /lectures). Never use for per-lecture access — that is 404."""

    status_code = 403
    code = "FORBIDDEN"

    def default_message(self) -> str:
        return "You are not permitted to do this."


class NotFoundError(ApiError):
    """Absent or inaccessible — the response never distinguishes the two."""

    status_code = 404
    code = "NOT_FOUND"

    def default_message(self) -> str:
        return "Not found."


class InvalidTransitionError(ApiError):
    status_code = 409
    code = "INVALID_TRANSITION"

    def default_message(self) -> str:
        return "That action conflicts with the current state."


class PayloadTooLargeError(ApiError):
    status_code = 413
    code = "PAYLOAD_TOO_LARGE"

    def default_message(self) -> str:
        return "The file is too large."


class UnsupportedMediaError(ApiError):
    status_code = 415
    code = "UNSUPPORTED_MEDIA_TYPE"

    def default_message(self) -> str:
        return "That file type is not supported."


class NotReadyError(ApiError):
    status_code = 422
    code = "NOT_READY"

    def default_message(self) -> str:
        return "This exists but its processing stage has not run yet."


class RateLimitedError(ApiError):
    status_code = 429
    code = "RATE_LIMITED"

    def __init__(self, message: str = "", *, retry_after: int = 60) -> None:
        super().__init__(message)
        self.retry_after = retry_after

    def default_message(self) -> str:
        return "Too many requests."


class ProviderUnavailableError(ApiError):
    status_code = 503
    code = "PROVIDER_UNAVAILABLE"

    def default_message(self) -> str:
        return "The model provider is unavailable and no local fallback succeeded."
