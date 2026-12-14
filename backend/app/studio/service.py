"""Project Studio + My Projects business logic.

- Catalog search/detail delegate to app/studio/catalog.py + search.py.
- Specification generation delegates to app/studio/specification.py via
  the configured AI provider (local Ollama by default).
- User projects are strictly owner-scoped: every query filters by the
  authenticated user's id, so one student can never read another's data.
- Creating a project / generating a spec fires a best-effort n8n event
  (app/automation) when a webhook is configured; failures never break
  the request.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.factory import get_provider
from app.automation import service as automation_service
from app.core.config import Settings
from app.models.project import Project
from app.models.user import User
from app.studio import specification as specification_module
from app.studio.exceptions import CatalogProjectNotFoundError

logger = logging.getLogger(__name__)


# -- catalog -------------------------------------------------------------

def get_catalog_project(project_id: str) -> dict:
    from app.studio import catalog

    project = catalog.get_project(project_id)
    if project is None:
        raise CatalogProjectNotFoundError(
            f"No sample catalog project with id '{project_id}'."
        )
    return {
        "id": project["id"],
        "title": project["title"],
        "description": project["description"],
        "category": project["category"],
        "difficulty": project["difficulty"],
        "required_skills": list(project["required_skills"]),
        "technologies": list(project["technologies"]),
        "overview": project["description"],
    }


# -- specification ---------------------------------------------------------

def generate_specification_for(
    settings: Settings, *, project_id: str, language: str, model: str | None = None
) -> tuple[dict, object, str, str]:
    """Returns (catalog_detail, validated_spec, provider_name, model)."""
    detail = get_catalog_project(project_id)
    provider = get_provider(settings)
    spec = specification_module.generate_specification(
        detail, language=language, provider=provider, model=model
    )
    effective_model = (model or settings.ollama_model).strip() or settings.ollama_model
    automation_service.post_event(
        settings,
        "project_spec_generated",
        {"catalog_id": project_id, "title": detail["title"]},
    )
    return detail, spec, provider.name, effective_model


# -- My Projects CRUD (owner-scoped) ----------------------------------------

def create_project(db: Session, user: User, data: dict, settings: Settings) -> Project:
    project = Project(user_id=user.id, **data)
    db.add(project)
    db.commit()
    db.refresh(project)
    automation_service.post_event(
        settings,
        "project_created",
        {
            "project_id": project.id,
            "title": project.title,
            "source": project.source,
            "status": project.status,
        },
    )
    return project


def list_projects(db: Session, user: User, status: str | None = None) -> list[Project]:
    stmt = (
        select(Project)
        .where(Project.user_id == user.id)
        .order_by(Project.created_at.desc(), Project.id.desc())
    )
    if status:
        stmt = stmt.where(Project.status == status)
    return list(db.scalars(stmt).all())


def get_own_project(db: Session, user: User, project_id: int) -> Project | None:
    return db.scalar(
        select(Project).where(
            Project.id == project_id, Project.user_id == user.id
        )
    )


def update_project(
    db: Session, project: Project, fields: dict
) -> Project:
    for key, value in fields.items():
        if value is not None:
            setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project: Project) -> None:
    db.delete(project)
    db.commit()
