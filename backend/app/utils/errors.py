from __future__ import annotations

from flask import Flask
from flask_limiter.errors import RateLimitExceeded
from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.exceptions import HTTPException

from .api import fail


class AppError(Exception):
    def __init__(self, code: int, message: str, http_status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def _handle_app_error(err: AppError):
        return fail(err.code, err.message, http_status=err.http_status)

    @app.errorhandler(OperationalError)
    def _handle_db_operational(err: OperationalError):
        app.logger.exception("database operational error")
        return fail(
            5001,
            "database connection error (check DATABASE_URL / MySQL user grants)",
            http_status=503,
        )

    @app.errorhandler(IntegrityError)
    def _handle_db_integrity(err: IntegrityError):
        app.logger.exception("database integrity error")
        return fail(5002, "database integrity error", http_status=409)

    @app.errorhandler(RateLimitExceeded)
    def _handle_rate_limit(err: RateLimitExceeded):
        # Do not leak too much info to attackers; keep message generic.
        return fail(4290, "too many requests", http_status=429)

    @app.errorhandler(HTTPException)
    def _handle_http_exception(err: HTTPException):
        return fail(1000 + (err.code or 0), err.description, http_status=err.code or 400)

    @app.errorhandler(Exception)
    def _handle_unexpected(err: Exception):
        app.logger.exception("unexpected server error")
        return fail(2000, "internal server error", http_status=500)

