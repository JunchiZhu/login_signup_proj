from __future__ import annotations

import os

from dotenv import load_dotenv


class Config:
    def __init__(self) -> None:
        env = os.getenv("FLASK_ENV", "development")
        # Avoid loading .env implicitly in production.
        if env != "production":
            load_dotenv()
        else:
            if os.getenv("DOTENV_LOAD", "0") == "1":
                load_dotenv()

        self.ENV = env
        self.DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

        self.SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev_only_change_me")
        if self.ENV == "production" and (
            self.SECRET_KEY in ("dev_only_change_me", "replace_me_with_a_long_random_string")
            or len(self.SECRET_KEY) < 32
        ):
            raise RuntimeError("FLASK_SECRET_KEY must be a strong random value in production")

        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("Missing required env var: DATABASE_URL")

        self.SQLALCHEMY_DATABASE_URI = database_url
        self.SQLALCHEMY_TRACK_MODIFICATIONS = False

        # Cookie-based session for login state
        self.SESSION_COOKIE_HTTPONLY = True
        self.SESSION_COOKIE_SAMESITE = "Lax"

        # When deploying behind HTTPS, set to True
        self.SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"

        self.FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

        # Rate limit storage (use Redis for multi-worker/production)
        self.RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")

        # Password reset (email OTP)
        self.PASSWORD_RESET_CODE_TTL_MIN = int(os.getenv("PASSWORD_RESET_CODE_TTL_MIN", "10"))
        self.PASSWORD_RESET_RESEND_COOLDOWN_SEC = int(
            os.getenv("PASSWORD_RESET_RESEND_COOLDOWN_SEC", "60")
        )
        self.PASSWORD_RESET_MAX_ATTEMPTS = int(os.getenv("PASSWORD_RESET_MAX_ATTEMPTS", "5"))

        # Email provider: delivery service is recommended for production
        # Options: tencent_ses | sendgrid | smtp
        self.EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "tencent_ses").strip().lower()

        # Tencent Cloud SES (delivery service)
        self.TENCENT_SECRET_ID = os.getenv("TENCENT_SECRET_ID", "")
        self.TENCENT_SECRET_KEY = os.getenv("TENCENT_SECRET_KEY", "")
        self.TENCENT_TOKEN = os.getenv("TENCENT_TOKEN", "")
        self.TENCENT_REGION = os.getenv("TENCENT_REGION", "ap-guangzhou")
        self.TENCENT_SES_ENDPOINT = os.getenv("TENCENT_SES_ENDPOINT", "ses.tencentcloudapi.com")
        self.TENCENT_SES_FROM = os.getenv("TENCENT_SES_FROM", "")
        self.TENCENT_SES_FROM_NAME = os.getenv("TENCENT_SES_FROM_NAME", "鸿观")
        # Recommended: template sending (some accounts require templates)
        self.TENCENT_SES_TEMPLATE_ID = os.getenv("TENCENT_SES_TEMPLATE_ID", "")
        # Template variable style:
        # - code_ttl: uses {{code}} and {{ttl_min}}
        # - contact_form: uses {{name}} {{email}} {{phone}} {{message}} (for existing templates)
        self.TENCENT_SES_TEMPLATE_STYLE = os.getenv("TENCENT_SES_TEMPLATE_STYLE", "code_ttl").strip().lower()

        # SendGrid (delivery service)
        self.SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
        self.SENDGRID_FROM = os.getenv("SENDGRID_FROM", "")
        self.SENDGRID_FROM_NAME = os.getenv("SENDGRID_FROM_NAME", "鸿观")

        # SMTP (fallback / optional)
        self.SMTP_HOST = os.getenv("SMTP_HOST", "")
        self.SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
        self.SMTP_USER = os.getenv("SMTP_USER", "")
        self.SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
        self.SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "1") == "1"
        self.SMTP_FROM = os.getenv("SMTP_FROM", self.SMTP_USER)
        self.SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "鸿观")
        # Keep backward compat with old name SMTP_DEBUG_LOG
        self.EMAIL_DEBUG_LOG = os.getenv("EMAIL_DEBUG_LOG", os.getenv("SMTP_DEBUG_LOG", "0")) == "1"
        self.SMTP_DEBUG_LOG = os.getenv("SMTP_DEBUG_LOG", "0") == "1"

