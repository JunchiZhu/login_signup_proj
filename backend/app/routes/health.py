from __future__ import annotations

from flask import Blueprint

from ..utils.api import ok

bp = Blueprint("health", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    return ok({"status": "ok"})

