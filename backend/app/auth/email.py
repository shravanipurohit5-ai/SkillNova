"""Password-reset email delivery — honest about what is configured.

Backends (``SKILLNOVA_EMAIL_BACKEND``):
- ``none`` (default): NO email is sent. Callers/UI must say reset emails
  are not configured; this module logs a warning instead of pretending.
- ``console``: appends the message (including the reset link) to a local
  log file (``backend/data/emails.log`` by default). DEVELOPMENT ONLY —
  it exists so the flow can be tested locally without an SMTP server.
- ``smtp``: real delivery via stdlib ``smtplib`` using the
  ``SKILLNOVA_SMTP_*`` settings (backend .env only, never frontend).

``email_is_configured`` depends only on server configuration, never on
whether an account exists, so API responses cannot leak account existence.
"""

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import Settings

logger = logging.getLogger(__name__)


def effective_backend(settings: Settings) -> str:
    backend = (settings.email_backend or "none").strip().lower()
    if backend == "smtp" and not settings.smtp_host.strip():
        return "none"
    return backend if backend in {"console", "smtp"} else "none"


def email_is_configured(settings: Settings) -> bool:
    return effective_backend(settings) != "none"


def _reset_link(settings: Settings, raw_token: str) -> str:
    base = settings.password_reset_frontend_url.rstrip("/")
    return f"{base}/?reset_token={raw_token}"


def build_reset_email(
    settings: Settings, *, to_email: str, name: str, raw_token: str
) -> EmailMessage:
    message = EmailMessage()
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message["Subject"] = "SkillNova AI — reset your password"
    minutes = settings.password_reset_expire_minutes
    message.set_content(
        f"Hi {name},\n\n"
        "We received a request to reset the password for your SkillNova AI "
        "student account.\n\n"
        f"Reset your password (link expires in {minutes} minutes):\n"
        f"{_reset_link(settings, raw_token)}\n\n"
        "If you did not request this, you can ignore this email — your "
        "password will not change.\n\n"
        "— SkillNova AI\n"
    )
    return message


def send_password_reset_email(
    settings: Settings, *, to_email: str, name: str, raw_token: str
) -> bool:
    """Deliver a reset email via the configured backend.

    Returns True only if the message was actually handed to the
    configured backend. With no backend configured, nothing is sent.
    """
    backend = effective_backend(settings)
    message = build_reset_email(
        settings, to_email=to_email, name=name, raw_token=raw_token
    )

    if backend == "none":
        logger.warning(
            "Password reset requested for %s but no email backend is "
            "configured (SKILLNOVA_EMAIL_BACKEND); no email was sent.",
            to_email,
        )
        return False

    if backend == "console":
        path = settings.resolved_email_console_file
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            # Write the decoded body (not raw quoted-printable) so the
            # local log shows the email exactly as a recipient would.
            handle.write(
                f"To: {to_email}\n"
                f"From: {message['From']}\n"
                f"Subject: {message['Subject']}\n\n"
                f"{message.get_content()}\n---\n"
            )
        logger.info("Password reset email written to %s (console backend)", path)
        return True

    # smtp backend
    try:
        with smtplib.SMTP(
            settings.smtp_host, settings.smtp_port, timeout=15
        ) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
        logger.info("Password reset email sent via SMTP to %s", to_email)
        return True
    except (OSError, smtplib.SMTPException) as exc:
        logger.exception("Failed to send password reset email via SMTP: %s", exc)
        return False
