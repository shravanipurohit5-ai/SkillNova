"""Password hashing and JWT handling (no plain-text passwords, ever).

Passwords: bcrypt (12 rounds, per-password random salt via gensalt).
Legacy PBKDF2-HMAC-SHA256 hashes from the previous version are still
verifiable here; the login service transparently re-hashes them to
bcrypt on the next successful login.

Tokens: HS256 JWTs via PyJWT, signed with the backend-only
``SKILLNOVA_AUTH_SECRET_KEY``. Each token carries a unique ``jti``
(used for server-side logout revocation) and ``ver`` (the user's token
version — bumped on password reset to invalidate older sessions).
``remember_me`` logins get a longer expiry than session logins.
"""

import base64
import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.auth.exceptions import InvalidTokenError
from app.core.config import Settings

_ALGORITHM = "HS256"
_BCRYPT_ROUNDS = 12
_LEGACY_SCHEME = "pbkdf2_sha256"
_BCRYPT_PREFIXES = ("$2a$", "$2b$", "$2y$")


# -- password hashing -----------------------------------------------------

def hash_password(password: str) -> str:
    """Hash a new password with bcrypt (never store plain text)."""
    digest = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    )
    return digest.decode("ascii")


def is_bcrypt_hash(stored_hash: str) -> bool:
    return stored_hash.startswith(_BCRYPT_PREFIXES)


def _verify_legacy_pbkdf2(password: str, stored_hash: str) -> bool:
    try:
        scheme, iterations, salt_b64, digest_b64 = stored_hash.split("$", 3)
        if scheme != _LEGACY_SCHEME:
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, expected)


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify against bcrypt hashes, falling back to legacy PBKDF2."""
    if is_bcrypt_hash(stored_hash):
        try:
            return bcrypt.checkpw(
                password.encode("utf-8"), stored_hash.encode("ascii")
            )
        except ValueError:
            return False
    if stored_hash.startswith(f"{_LEGACY_SCHEME}$"):
        return _verify_legacy_pbkdf2(password, stored_hash)
    return False


def needs_rehash(stored_hash: str) -> bool:
    """True for legacy hashes that should be upgraded to bcrypt."""
    return not is_bcrypt_hash(stored_hash)


# -- JWT --------------------------------------------------------------------

def create_access_token(
    user_id: int,
    email: str,
    settings: Settings,
    *,
    remember_me: bool = False,
    token_version: int = 1,
) -> str:
    now = datetime.now(timezone.utc)
    if remember_me:
        expires = now + timedelta(days=settings.auth_remember_token_expire_days)
    else:
        expires = now + timedelta(minutes=settings.auth_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "email": email,
        "jti": uuid.uuid4().hex,
        "ver": int(token_version),
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, settings.auth_secret_key, algorithm=_ALGORITHM)


def decode_access_token(token: str, settings: Settings) -> dict:
    try:
        return jwt.decode(
            token, settings.auth_secret_key, algorithms=[_ALGORITHM]
        )
    except jwt.PyJWTError as exc:
        raise InvalidTokenError("Invalid or expired token.") from exc
