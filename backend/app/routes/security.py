from __future__ import annotations

import secrets

from flask import Blueprint, session

from ..utils.api import ok

bp = Blueprint("security", __name__, url_prefix="/api")


@bp.get("/csrf")
def csrf_token():
    """
    Returns a CSRF token bound to the current session cookie.
    Frontend should send it in `X-CSRF-Token` for unsafe requests.
    """
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return ok({"csrf_token": token})

