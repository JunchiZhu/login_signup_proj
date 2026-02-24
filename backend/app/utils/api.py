from __future__ import annotations

from typing import Any


def ok(data: Any = None, message: str = "success") -> tuple[dict, int]:
    return {"code": 0, "message": message, "data": data if data is not None else {}}, 200


def fail(code: int, message: str, http_status: int = 400, data: Any = None) -> tuple[dict, int]:
    return {"code": code, "message": message, "data": data if data is not None else {}}, http_status

