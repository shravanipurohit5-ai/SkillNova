"""User model (students) — passwords are stored only as salted hashes."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, JSON, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    # Stored lower-cased; uniqueness enforced by the database.
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    # bcrypt hash (see app/auth/security.py) — never plain text.
    # Legacy PBKDF2 hashes are verified once and upgraded on login.
    password_hash: Mapped[str] = mapped_column(String(512))
    # Bumped on password reset to invalidate all previously issued JWTs.
    token_version: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )
    # Student profile (set after registration via PATCH /auth/me/profile):
    # account_type: school | college | engineering (nullable until chosen)
    account_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # level: beginner | intermediate | advanced (nullable until chosen)
    level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # interests: subset of [python, ai, ml, web, android, java]
    interests: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    def to_public_dict(self) -> dict:
        """Serialisable user view — never includes the password hash."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "account_type": self.account_type,
            "level": self.level,
            "interests": list(self.interests or []),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
