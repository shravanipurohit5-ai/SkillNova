"""Authentication routes: sign up, log in, current user, student profile.

``POST /auth/signup``, ``POST /auth/login``, ``POST /auth/forgot-password``
and ``POST /auth/reset-password`` are public; ``GET /auth/me``,
``PATCH /auth/me/profile`` and ``POST /auth/logout`` require a valid,
non-revoked Bearer JWT (401 otherwise) — these are the protected
student-dashboard API routes, scoped to the token owner's own data.
Passwords are only ever handled as bcrypt hashes (see app/auth/security.py).
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.auth import service as auth_service
from app.auth.email import email_is_configured
from app.auth.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidTokenError,
)
from app.auth.security import decode_access_token
from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    MessageResponse,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the Bearer token to a user, or raise 401."""
    if not authorization or not authorization.strip():
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    parts = authorization.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(status_code=401, detail="Invalid authorization header. Please log in again.")
    try:
        payload = decode_access_token(parts[1].strip(), settings)
    except InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please log in again.") from exc
    try:
        user_id = int(payload.get("sub", ""))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid session. Please log in again.") from exc
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Account not found. Please log in again.")
    # Token version: bumped on password reset -> older sessions die here.
    try:
        token_version = int(payload.get("ver", 1))
    except (TypeError, ValueError):
        token_version = 1
    if token_version != (user.token_version or 1):
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please log in again.")
    # Server-side logout revocation (per-token jti denylist).
    if auth_service.is_token_revoked(db, payload.get("jti")):
        raise HTTPException(status_code=401, detail="You have been logged out. Please log in again.")
    return user


@router.post("/signup", response_model=TokenResponse, status_code=201)
def signup(
    request: SignupRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user, token = auth_service.register(
            db,
            name=request.name,
            email=request.email,
            password=request.password,
            settings=settings,
        )
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"access_token": token, "token_type": "bearer", "user": user.to_public_dict()}


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user, token = auth_service.login(
            db,
            email=request.email,
            password=request.password,
            remember_me=request.remember_me,
            settings=settings,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"access_token": token, "token_type": "bearer", "user": user.to_public_dict()}


@router.post("/logout", response_model=MessageResponse)
def logout(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Revoke the current access token server-side (secure logout)."""
    token = ""
    if authorization:
        parts = authorization.strip().split(None, 1)
        if len(parts) == 2:
            token = parts[1].strip()
    if token:
        payload = decode_access_token(token, settings)
        expires = payload.get("exp")
        expires_at = (
            datetime.fromtimestamp(expires, tz=timezone.utc)
            if isinstance(expires, (int, float))
            else datetime.now(timezone.utc)
        )
        auth_service.revoke_access_token(
            db, user_id=current_user.id, jti=str(payload.get("jti", "")), expires_at=expires_at
        )
    return {"message": "Logged out successfully."}


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    request: ForgotPasswordRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> dict:
    """Request a reset email. Same response for known/unknown emails;
    email_configured reflects only server mail configuration."""
    auth_service.request_password_reset(db, request.email, settings)
    return {
        "message": (
            "If an account exists for this email address, a password "
            "reset link has been sent. It expires in 30 minutes."
        ),
        "email_configured": email_is_configured(settings),
    }


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> dict:
    try:
        auth_service.reset_password(
            db, raw_token=request.token, new_password=request.new_password
        )
    except InvalidResetTokenError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "message": (
            "Your password has been reset. All previous sessions have "
            "been signed out — please log in with your new password."
        )
    }


@router.get("/me", response_model=UserResponse)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me/profile", response_model=UserResponse)
def update_my_profile(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    user = auth_service.update_profile(
        db,
        current_user,
        name=request.name,
        account_type=request.account_type,
        level=request.level,
        interests=request.interests,
    )
    return user.to_public_dict()
