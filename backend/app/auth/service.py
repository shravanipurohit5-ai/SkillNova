"""Authentication business logic: register, login, profile.

Passwords are verified against salted PBKDF2 hashes (app/auth/security.py)
and are never stored or returned in plain text. Successful register/login
return a short-lived JWT plus the public user profile; the profile fields
(account type, level, interests) are completed via update_profile.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.email import send_password_reset_email
from app.auth.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidResetTokenError,
)
from app.auth.security import (
    create_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.models.auth_token import PasswordResetToken, RevokedToken
from app.core.config import Settings
from app.models.user import User


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(
        select(User).where(User.email == _normalize_email(email))
    )


def register(
    db: Session, *, name: str, email: str, password: str, settings: Settings
) -> tuple[User, str]:
    """Create a student account; returns (user, access_token)."""
    normalized = _normalize_email(email)
    if get_user_by_email(db, normalized) is not None:
        raise EmailAlreadyRegisteredError(
            "An account with this email already exists. Please log in instead."
        )
    user = User(
        name=name.strip(),
        email=normalized,
        password_hash=hash_password(password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:  # race: another request registered first
        db.rollback()
        raise EmailAlreadyRegisteredError(
            "An account with this email already exists. Please log in instead."
        ) from exc
    db.refresh(user)
    token = create_access_token(
        user.id, user.email, settings, token_version=user.token_version
    )
    return user, token


def login(
    db: Session,
    *,
    email: str,
    password: str,
    remember_me: bool,
    settings: Settings,
) -> tuple[User, str]:
    """Verify credentials; unknown email and wrong password look identical."""
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError("Invalid email or password.")
    if needs_rehash(user.password_hash):
        # Transparent upgrade: legacy PBKDF2 hash -> bcrypt on login.
        user.password_hash = hash_password(password)
        db.commit()
        db.refresh(user)
    token = create_access_token(
        user.id,
        user.email,
        settings,
        remember_me=remember_me,
        token_version=user.token_version,
    )
    return user, token


# -- logout revocation ----------------------------------------------------

def revoke_access_token(
    db: Session, *, user_id: int, jti: str, expires_at: datetime
) -> None:
    """Record a JWT as revoked so logout actually invalidates it."""
    if not jti:
        return
    existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if existing is not None:
        return
    db.add(
        RevokedToken(jti=jti, user_id=user_id, expires_at=expires_at)
    )
    db.commit()


def is_token_revoked(db: Session, jti: str | None) -> bool:
    if not jti:
        return False
    return (
        db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
        is not None
    )


# -- password reset ---------------------------------------------------------

def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def request_password_reset(db: Session, email: str, settings: Settings) -> None:
    """Create a reset token for the account (if any) and email it.

    Unknown emails are a silent no-op here; the API response is the same
    either way, so account existence is never revealed. The raw token is
    only ever sent to the account's verified email — never returned by
    the API and never stored (only its SHA-256 hash is).
    """
    user = get_user_by_email(db, email)
    if user is None:
        return
    now = datetime.now(timezone.utc)
    outstanding = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all()
    for record in outstanding:
        record.used_at = now

    raw_token = secrets.token_urlsafe(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_reset_token(raw_token),
            expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
        )
    )
    db.commit()
    send_password_reset_email(
        settings, to_email=user.email, name=user.name, raw_token=raw_token
    )


def reset_password(
    db: Session, *, raw_token: str, new_password: str
) -> User:
    """Consume a reset token and set a new bcrypt password.

    Also bumps token_version, invalidating every previously issued JWT
    for this user (all sessions must log in again with the new password).
    """
    record = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == _hash_reset_token(raw_token)
        )
    )
    now = datetime.now(timezone.utc)
    if (
        record is None
        or record.used_at is not None
        or _as_utc(record.expires_at) <= now
    ):
        raise InvalidResetTokenError(
            "This password reset link is invalid or has expired. "
            "Please request a new one."
        )
    user = db.get(User, record.user_id)
    if user is None:
        raise InvalidResetTokenError(
            "This password reset link is invalid or has expired. "
            "Please request a new one."
        )
    user.password_hash = hash_password(new_password)
    user.token_version = (user.token_version or 1) + 1
    record.used_at = now
    others = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all()
    for other in others:
        other.used_at = now
    db.commit()
    db.refresh(user)
    return user


def update_profile(
    db: Session,
    user: User,
    *,
    name: str | None = None,
    account_type: str | None = None,
    level: str | None = None,
    interests: list[str] | None = None,
) -> User:
    """Update student profile fields (only provided fields change)."""
    if name is not None:
        user.name = name
    if account_type is not None:
        user.account_type = account_type
    if level is not None:
        user.level = level
    if interests is not None:
        user.interests = list(interests)
    db.commit()
    db.refresh(user)
    return user
