from __future__ import annotations

from flask import Flask, Response


def apply_security_headers(app: Flask) -> None:
    @app.after_request
    def _headers(resp: Response):
        # Basic hardening headers for API responses
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
        return resp

