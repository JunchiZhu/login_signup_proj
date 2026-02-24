from __future__ import annotations

from datetime import datetime, timedelta
import re

from flask import Blueprint, current_app, request, session
from itsdangerous import BadSignature, TimestampSigner

from ..extensions import db, limiter
from ..models import PasswordResetCode, User
from ..utils.api import fail, ok
from ..utils.errors import AppError
from ..utils.mailer import MailerConfig, send_email
from ..utils.password_reset import constant_time_equals, generate_otp_code, hash_otp_code
from ..utils.security import hash_password, verify_password

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_GENERIC_RESET_MSG = "如果该账号存在，我们将发送验证码"


def _get_json() -> dict:
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        raise AppError(4001, "invalid json body")
    return data


def _normalize_email(raw: str) -> str:
    return (raw or "").strip().lower()


def _require_logged_in_user() -> User:
    uid = session.get("uid")
    if not uid:
        raise AppError(4010, "unauthorized", http_status=401)
    user = db.session.get(User, uid)
    if not user:
        session.pop("uid", None)
        raise AppError(4010, "unauthorized", http_status=401)
    return user


@bp.post("/register")
@limiter.limit("5 per minute")
def register():
    data = _get_json()
    email = _normalize_email(data.get("email", ""))
    password = (data.get("password") or "").strip()
    company_name = (data.get("company_name") or "").strip() or None

    if not email:
        return fail(4101, "email is required")
    if not _EMAIL_RE.match(email):
        return fail(4102, "invalid email format")
    if not password:
        return fail(4103, "password is required")
    if len(password) < 8:
        return fail(4104, "password must be at least 8 characters")

    exists = User.query.filter_by(email=email).first()
    if exists:
        return fail(4105, "email already registered", http_status=409)

    user = User(
        email=email,
        password_hash=hash_password(password),
        company_name=company_name,
        role="user",
        status="active",
    )
    db.session.add(user)
    db.session.commit()

    session["uid"] = user.id
    return ok({"user": user.to_public_dict()})


@bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = _get_json()
    email = _normalize_email(data.get("email", ""))
    password = (data.get("password") or "").strip()
    remember = bool(data.get("remember"))

    if not email:
        return fail(4201, "email is required")
    if not password:
        return fail(4202, "password is required")

    user = User.query.filter_by(email=email).first()
    if not user or not verify_password(password, user.password_hash):
        return fail(4203, "invalid credentials", http_status=401)
    if user.status != "active":
        return fail(4204, "user is not active", http_status=403)

    session["uid"] = user.id
    session.permanent = remember
    return ok({"user": user.to_public_dict()})


@bp.get("/me")
def me():
    user = _require_logged_in_user()
    return ok({"user": user.to_public_dict()})


@bp.post("/logout")
def logout():
    session.pop("uid", None)
    return ok({})


@bp.post("/password/reset/request")
@limiter.limit("5 per minute")
def request_password_reset():
    data = _get_json()
    email = _normalize_email(data.get("email", ""))
    if not email:
        return fail(4301, "email is required")
    if not _EMAIL_RE.match(email):
        return fail(4302, "invalid email format")

    # Anti-enumeration: always return success-like response.
    user = User.query.filter_by(email=email).first()

    ttl_min = int(current_app.config["PASSWORD_RESET_CODE_TTL_MIN"])
    now = datetime.utcnow()

    # If user doesn't exist, do not send; still return generic success.
    if not user:
        return ok({}, message=_GENERIC_RESET_MSG)

    code = generate_otp_code(6)
    code_hash = hash_otp_code(email, code, current_app.secret_key)

    record = PasswordResetCode(
        email=email,
        code_hash=code_hash,
        expires_at=now + timedelta(minutes=ttl_min),
        used_at=None,
        attempts=0,
    )

    mail_cfg = MailerConfig(
        provider=current_app.config["EMAIL_PROVIDER"],
        tencent_secret_id=current_app.config["TENCENT_SECRET_ID"],
        tencent_secret_key=current_app.config["TENCENT_SECRET_KEY"],
        tencent_token=current_app.config["TENCENT_TOKEN"],
        tencent_region=current_app.config["TENCENT_REGION"],
        tencent_ses_endpoint=current_app.config["TENCENT_SES_ENDPOINT"],
        tencent_from=current_app.config["TENCENT_SES_FROM"],
        tencent_from_name=current_app.config["TENCENT_SES_FROM_NAME"],
        tencent_template_id=current_app.config["TENCENT_SES_TEMPLATE_ID"],
        sendgrid_api_key=current_app.config["SENDGRID_API_KEY"],
        sendgrid_from=current_app.config["SENDGRID_FROM"],
        sendgrid_from_name=current_app.config["SENDGRID_FROM_NAME"],
        host=current_app.config["SMTP_HOST"],
        port=int(current_app.config["SMTP_PORT"]),
        user=current_app.config["SMTP_USER"],
        password=current_app.config["SMTP_PASSWORD"],
        use_tls=bool(current_app.config["SMTP_USE_TLS"]),
        mail_from=current_app.config["SMTP_FROM"],
        from_name=current_app.config["SMTP_FROM_NAME"],
        debug_log=bool(current_app.config["EMAIL_DEBUG_LOG"]),
    )

    subject = "密码重置验证码"
    text = f"验证码：{code}\n有效期：{ttl_min} 分钟"

    template_style = (current_app.config.get("TENCENT_SES_TEMPLATE_STYLE") or "code_ttl").lower()
    if template_style == "contact_form":
        template_vars = {
            "name": "鸿观安全中心",
            "email": email,
            "phone": "-",
            "message": (
                f"验证码：{code}\n"
                f"有效期：{ttl_min} 分钟\n\n"
                "如果不是你本人操作，请忽略此邮件。"
            ),
        }
    else:
        template_vars = {"code": code, "ttl_min": ttl_min}

    try:
        send_email(
            mail_cfg,
            email,
            subject,
            text,
            template_vars=template_vars,
        )
        if mail_cfg.debug_log:
            current_app.logger.info("password reset code for %s: %s", email, code)
    except Exception as e:
        current_app.logger.exception("failed to send password reset email")
        raise AppError(4304, "failed to send email (check SMTP settings)", http_status=502) from e

    # Only persist after the email is sent successfully.
    PasswordResetCode.query.filter_by(email=email, used_at=None).update({"used_at": now})
    record.created_at = now
    db.session.add(record)
    db.session.commit()

    return ok({}, message=_GENERIC_RESET_MSG)


@bp.post("/password/reset/verify")
@limiter.limit("10 per minute")
def verify_password_reset_code():
    data = _get_json()
    email = _normalize_email(data.get("email", ""))
    code = (data.get("code") or "").strip()

    if not email:
        return fail(4501, "email is required")
    if not _EMAIL_RE.match(email):
        return fail(4502, "invalid email format")
    if not code or len(code) != 6 or not code.isdigit():
        return fail(4503, "invalid code")

    user = User.query.filter_by(email=email).first()
    if not user:
        return fail(4504, "invalid code or expired", http_status=400)

    now = datetime.utcnow()
    record = (
        PasswordResetCode.query.filter_by(email=email, used_at=None)
        .order_by(PasswordResetCode.id.desc())
        .first()
    )
    if not record or record.expires_at < now:
        return fail(4504, "invalid code or expired", http_status=400)

    max_attempts = int(current_app.config["PASSWORD_RESET_MAX_ATTEMPTS"])
    if record.attempts >= max_attempts:
        record.used_at = now
        db.session.commit()
        return fail(4505, "too many attempts, please request a new code", http_status=429)

    expected = hash_otp_code(email, code, current_app.secret_key)
    if not constant_time_equals(expected, record.code_hash):
        record.attempts += 1
        db.session.commit()
        return fail(4504, "invalid code or expired", http_status=400)

    signer = TimestampSigner(current_app.secret_key, salt="pwd-reset")
    token = signer.sign(f"{email}:{record.id}").decode("utf-8")
    return ok({"reset_token": token}, message="verified")


@bp.post("/password/reset/complete")
@limiter.limit("10 per minute")
def complete_password_reset():
    data = _get_json()
    reset_token = (data.get("reset_token") or "").strip()
    new_password = (data.get("new_password") or "").strip()

    if not reset_token:
        return fail(4601, "reset_token is required")
    if not new_password:
        return fail(4603, "new_password is required")
    if len(new_password) < 8:
        return fail(4604, "password must be at least 8 characters")

    ttl_min = int(current_app.config["PASSWORD_RESET_CODE_TTL_MIN"])
    signer = TimestampSigner(current_app.secret_key, salt="pwd-reset")
    try:
        raw = signer.unsign(reset_token, max_age=ttl_min * 60).decode("utf-8")
    except BadSignature:
        return fail(4605, "invalid or expired token", http_status=400)

    try:
        email, rid = raw.split(":", 1)
        record_id = int(rid)
    except Exception:
        return fail(4605, "invalid or expired token", http_status=400)

    user = User.query.filter_by(email=email).first()
    if not user:
        return fail(4605, "invalid or expired token", http_status=400)

    now = datetime.utcnow()
    record = db.session.get(PasswordResetCode, record_id)
    if not record or record.email != email or record.used_at is not None or record.expires_at < now:
        return fail(4605, "invalid or expired token", http_status=400)

    user.password_hash = hash_password(new_password)
    record.used_at = now
    db.session.commit()

    return ok({}, message="password updated")


@bp.post("/password/change")
def change_password():
    user = _require_logged_in_user()
    data = _get_json()
    old_password = (data.get("old_password") or "").strip()
    new_password = (data.get("new_password") or "").strip()

    if not old_password:
        return fail(4701, "old_password is required")
    if not new_password:
        return fail(4702, "new_password is required")
    if len(new_password) < 8:
        return fail(4703, "password must be at least 8 characters")
    if not verify_password(old_password, user.password_hash):
        return fail(4704, "old password is incorrect", http_status=401)

    user.password_hash = hash_password(new_password)
    db.session.commit()
    return ok({}, message="password updated")


@bp.post("/password/reset/confirm")
def confirm_password_reset():
    data = _get_json()
    email = _normalize_email(data.get("email", ""))
    code = (data.get("code") or "").strip()
    new_password = (data.get("new_password") or "").strip()

    if not email:
        return fail(4401, "email is required")
    if not _EMAIL_RE.match(email):
        return fail(4402, "invalid email format")
    if not code or len(code) != 6 or not code.isdigit():
        return fail(4403, "invalid code")
    if not new_password:
        return fail(4404, "new_password is required")
    if len(new_password) < 8:
        return fail(4405, "password must be at least 8 characters")

    user = User.query.filter_by(email=email).first()
    # Anti-enumeration: same message for missing user / invalid code
    if not user:
        return fail(4406, "invalid code or expired", http_status=400)

    now = datetime.utcnow()
    record = (
        PasswordResetCode.query.filter_by(email=email, used_at=None)
        .order_by(PasswordResetCode.id.desc())
        .first()
    )
    if not record or record.expires_at < now:
        return fail(4406, "invalid code or expired", http_status=400)

    max_attempts = int(current_app.config["PASSWORD_RESET_MAX_ATTEMPTS"])
    if record.attempts >= max_attempts:
        record.used_at = now
        db.session.commit()
        return fail(4407, "too many attempts, please request a new code", http_status=429)

    expected = hash_otp_code(email, code, current_app.secret_key)
    if not constant_time_equals(expected, record.code_hash):
        record.attempts += 1
        db.session.commit()
        return fail(4406, "invalid code or expired", http_status=400)

    user.password_hash = hash_password(new_password)
    record.used_at = now
    db.session.commit()

    # Do not auto-login; just confirm success.
    return ok({}, message="password updated")

