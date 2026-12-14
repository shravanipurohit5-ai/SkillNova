"""User project model — every row belongs to exactly one user.

Projects are created from the sample catalog or from an AI-generated
specification (stored as JSON). All queries in the service layer filter
by ``user_id`` so students can only ever access their own projects.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    difficulty: Mapped[str | None] = mapped_column(String(30), nullable=True)
    technologies: Mapped[list] = mapped_column(JSON, default=list)
    # saved | in_progress | completed
    status: Mapped[str] = mapped_column(String(30), default="saved", index=True)
    # catalog | ai_spec — where this saved project came from
    source: Mapped[str] = mapped_column(String(30), default="catalog")
    # Sample-catalog slug when source == "catalog" (nullable for AI specs).
    catalog_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Full AI specification JSON when source == "ai_spec" (nullable).
    spec: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "difficulty": self.difficulty,
            "technologies": list(self.technologies or []),
            "status": self.status,
            "source": self.source,
            "catalog_id": self.catalog_id,
            "spec": self.spec,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
