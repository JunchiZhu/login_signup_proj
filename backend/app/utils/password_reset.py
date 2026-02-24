from __future__ import annotations

import hmac
import hashlib
import secrets


def generate_otp_code(length: int = 6) -> str:
    if length <= 0:
        raise ValueError("length must be > 0")
    n = 10**length
    return str(secrets.randbelow(n)).zfill(length)


def hash_otp_code(email: str, code: str, secret_key: str) -> str:
    payload = f"{email}:{code}:{secret_key}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a or "", b or "")

