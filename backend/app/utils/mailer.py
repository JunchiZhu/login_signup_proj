from __future__ import annotations

import base64
import hashlib
import hmac
import json
import smtplib
from email.message import EmailMessage
from time import gmtime, strftime, time
from typing import Literal

import requests


class MailerConfig:
    def __init__(
        self,
        provider: Literal["tencent_ses", "sendgrid", "smtp"] = "tencent_ses",
        # Tencent SES (API 3.0 / TC3-HMAC-SHA256)
        tencent_secret_id: str = "",
        tencent_secret_key: str = "",
        tencent_token: str = "",
        tencent_region: str = "ap-guangzhou",
        tencent_ses_endpoint: str = "ses.tencentcloudapi.com",
        tencent_from: str = "",
        tencent_from_name: str = "",
        tencent_template_id: str = "",
        sendgrid_api_key: str = "",
        sendgrid_from: str = "",
        sendgrid_from_name: str = "",
        host: str = "",
        port: int = 587,
        user: str = "",
        password: str = "",
        use_tls: bool = True,
        mail_from: str = "",
        from_name: str = "",
        debug_log: bool = False,
    ) -> None:
        self.provider = provider
        self.tencent_secret_id = tencent_secret_id
        self.tencent_secret_key = tencent_secret_key
        self.tencent_token = tencent_token
        self.tencent_region = tencent_region
        self.tencent_ses_endpoint = tencent_ses_endpoint
        self.tencent_from = tencent_from
        self.tencent_from_name = tencent_from_name
        self.tencent_template_id = tencent_template_id
        self.sendgrid_api_key = sendgrid_api_key
        self.sendgrid_from = sendgrid_from
        self.sendgrid_from_name = sendgrid_from_name
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.use_tls = use_tls
        self.mail_from = mail_from
        self.from_name = from_name
        self.debug_log = debug_log


def send_email(
    cfg: MailerConfig,
    to_email: str,
    subject: str,
    text_body: str,
    template_vars: dict | None = None,
) -> None:
    provider = (cfg.provider or "tencent_ses").lower()
    if provider == "tencent_ses":
        _send_via_tencent_ses(cfg, to_email, subject, text_body, template_vars=template_vars)
        return
    if provider == "sendgrid":
        _send_via_sendgrid(cfg, to_email, subject, text_body)
        return
    if provider == "smtp":
        _send_via_smtp(cfg, to_email, subject, text_body)
        return
    raise RuntimeError(f"unknown EMAIL_PROVIDER: {cfg.provider}")


def _send_via_sendgrid(cfg: MailerConfig, to_email: str, subject: str, text_body: str) -> None:
    if not cfg.sendgrid_api_key:
        raise RuntimeError("SENDGRID_API_KEY is required when EMAIL_PROVIDER=sendgrid")
    if not cfg.sendgrid_from:
        raise RuntimeError("SENDGRID_FROM is required when EMAIL_PROVIDER=sendgrid")

    payload = {
        "personalizations": [{"to": [{"email": to_email}]}],
        "from": {
            "email": cfg.sendgrid_from,
            **({"name": cfg.sendgrid_from_name} if cfg.sendgrid_from_name else {}),
        },
        "subject": subject,
        "content": [{"type": "text/plain", "value": text_body}],
    }

    resp = requests.post(
        "https://api.sendgrid.com/v3/mail/send",
        headers={
            "Authorization": f"Bearer {cfg.sendgrid_api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps(payload),
        timeout=20,
    )

    if resp.status_code != 202:
        raise RuntimeError(f"sendgrid error: {resp.status_code} {resp.text[:500]}")


def _send_via_smtp(cfg: MailerConfig, to_email: str, subject: str, text_body: str) -> None:
    if not cfg.host:
        raise RuntimeError("SMTP_HOST is required when EMAIL_PROVIDER=smtp")
    if not cfg.mail_from:
        raise RuntimeError("SMTP_FROM (or SMTP_USER) is required when EMAIL_PROVIDER=smtp")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{cfg.from_name} <{cfg.mail_from}>" if cfg.from_name else cfg.mail_from
    msg["To"] = to_email
    msg.set_content(text_body)

    with smtplib.SMTP(cfg.host, cfg.port, timeout=20) as smtp:
        smtp.ehlo()
        if cfg.use_tls:
            smtp.starttls()
            smtp.ehlo()
        if cfg.user:
            smtp.login(cfg.user, cfg.password)
        smtp.send_message(msg)


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _send_via_tencent_ses(
    cfg: MailerConfig,
    to_email: str,
    subject: str,
    text_body: str,
    template_vars: dict | None = None,
) -> None:
    """
    Tencent Cloud SES SendEmail (API 2020-10-02, Signature v3 / TC3-HMAC-SHA256).

    Notes:
    - Some accounts can only send emails via Template. If you see "WithOutPermission",
      set TENCENT_SES_TEMPLATE_ID and use template sending.
    """

    if not cfg.tencent_secret_id or not cfg.tencent_secret_key:
        raise RuntimeError("TENCENT_SECRET_ID / TENCENT_SECRET_KEY are required for EMAIL_PROVIDER=tencent_ses")
    if not cfg.tencent_from:
        raise RuntimeError("TENCENT_SES_FROM is required for EMAIL_PROVIDER=tencent_ses")

    host = cfg.tencent_ses_endpoint or "ses.tencentcloudapi.com"
    region = cfg.tencent_region or "ap-guangzhou"

    # Request payload
    payload: dict = {
        "FromEmailAddress": (
            f"{cfg.tencent_from_name} <{cfg.tencent_from}>"
            if cfg.tencent_from_name
            else cfg.tencent_from
        ),
        "Destination": [to_email],
        "Subject": subject,
    }

    # Prefer template sending when template id provided
    if cfg.tencent_template_id:
        # Keep payload generic; template content is managed in console.
        # Provide explicit variables for enterprise templates.
        payload["Template"] = {
            "TemplateID": int(cfg.tencent_template_id),
            "TemplateData": json.dumps(template_vars or {}, ensure_ascii=False),
        }
    else:
        # Fallback to Simple (may require special permission).
        payload["Simple"] = {
            "Text": base64.b64encode(text_body.encode("utf-8")).decode("ascii")
        }

    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    service = "ses"
    algorithm = "TC3-HMAC-SHA256"
    timestamp = int(time())
    date = strftime("%Y-%m-%d", gmtime(timestamp))

    canonical_headers = f"content-type:application/json\nhost:{host}\n"
    signed_headers = "content-type;host"
    canonical_request = (
        "POST\n/\n\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{_sha256_hex(body)}"
    )

    credential_scope = f"{date}/{service}/tc3_request"
    string_to_sign = (
        f"{algorithm}\n{timestamp}\n{credential_scope}\n{_sha256_hex(canonical_request.encode('utf-8'))}"
    )

    secret_date = _hmac_sha256(f"TC3{cfg.tencent_secret_key}".encode("utf-8"), date)
    secret_service = _hmac_sha256(secret_date, service)
    secret_signing = _hmac_sha256(secret_service, "tc3_request")
    signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"{algorithm} Credential={cfg.tencent_secret_id}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    headers = {
        "Authorization": authorization,
        "Content-Type": "application/json",
        "Host": host,
        "X-TC-Action": "SendEmail",
        "X-TC-Version": "2020-10-02",
        "X-TC-Timestamp": str(timestamp),
        "X-TC-Region": region,
    }
    if cfg.tencent_token:
        headers["X-TC-Token"] = cfg.tencent_token

    resp = requests.post(f"https://{host}/", headers=headers, data=body, timeout=20)
    try:
        data = resp.json()
    except Exception:
        raise RuntimeError(f"tencent ses error: {resp.status_code} {resp.text[:500]}")

    # Tencent API errors are in Response.Error
    r = data.get("Response") if isinstance(data, dict) else None
    if not isinstance(r, dict):
        raise RuntimeError(f"tencent ses invalid response: {str(data)[:500]}")
    if "Error" in r:
        err = r.get("Error") or {}
        code = err.get("Code", "UnknownError")
        msg = err.get("Message", "")
        raise RuntimeError(f"tencent ses error: {code} {msg}")

    if resp.status_code not in (200, 202):
        raise RuntimeError(f"tencent ses http error: {resp.status_code} {json.dumps(r)[:500]}")

