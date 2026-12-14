"""Domain errors for authentication (mapped to HTTP in app/api/auth.py)."""


class AuthError(Exception):
    """Base class for auth failures."""


class EmailAlreadyRegisteredError(AuthError):
    """Sign-up attempted with an email that already has an account (409)."""


class InvalidCredentialsError(AuthError):
    """Login failed — deliberately generic so it never reveals whether
    the email exists or only the password was wrong (401)."""


class InvalidTokenError(AuthError):
    """Bearer token missing/invalid/expired for a protected route (401)."""


class UserNotFoundError(AuthError):
    """Token references a user that no longer exists (401)."""


class InvalidResetTokenError(AuthError):
    """Password-reset token is unknown, already used, or expired (400)."""
