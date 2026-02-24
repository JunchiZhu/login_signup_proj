from __future__ import annotations

from flask import Flask, request, session

from .api import fail


def csrf_protect(app: Flask) -> None:
    """
    Double-submit style protection for cookie-based sessions:
    - frontend fetches /api/csrf to get a token bound to session
    - unsafe requests must include X-CSRF-Token matching session token
    """

    @app.before_request
    def _csrf_check():
        if not request.path.startswith("/api/"):
            return None
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None

        expected = session.get("csrf_token")
        if not expected:
            # Force client to fetch /api/csrf first.
            return fail(4901, "missing csrf token", http_status=403)

        got = request.headers.get("X-CSRF-Token", "")
        if not got or got != expected:
            return fail(4902, "invalid csrf token", http_status=403)

        return None

