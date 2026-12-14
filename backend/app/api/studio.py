"""Project Studio + My Projects routes.

Catalog search/details and AI specification generation live under
``/studio``; per-user saved projects live under ``/projects`` and are
always scoped to the authenticated user (another student's project id
simply returns 404, never their data).
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.ai.base import AiProviderUnavailableError
from app.api.auth import get_current_user
from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.studio import (
    CreateProjectRequest,
    GenerateSpecRequest,
    GenerateSpecResponse,
    ProjectStatus,
    StudioProjectDetail,
    StudioSearchResponse,
    UpdateProjectRequest,
    UserProjectResponse,
)
from app.studio import catalog
from app.studio import service as studio_service
from app.studio.exceptions import CatalogProjectNotFoundError, SpecGenerationError
from app.studio.search import get_search_index

router = APIRouter(tags=["Project Studio"])


# -- catalog search / details -------------------------------------------------

@router.get("/studio/search", response_model=StudioSearchResponse)
def studio_search(
    query: str = Query(default="", max_length=500),
    category: str | None = Query(default=None, max_length=80),
    difficulty: str | None = Query(default=None, max_length=30),
    technology: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict:
    projects = get_search_index().search(
        query=query,
        category=category,
        difficulty=difficulty,
        technology=technology,
        limit=limit,
    )
    return {
        "dataset_status": "sample",
        "dataset_notice": catalog.dataset_notice,
        "projects": projects,
    }


@router.get("/studio/projects/{project_id}", response_model=StudioProjectDetail)
def studio_project_detail(project_id: str) -> dict:
    try:
        return studio_service.get_catalog_project(project_id)
    except CatalogProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/studio/generate-specification", response_model=GenerateSpecResponse)
def generate_specification(
    request: GenerateSpecRequest,
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        _detail, spec, provider_name, model = studio_service.generate_specification_for(
            settings,
            project_id=request.project_id,
            language=request.language,
            model=request.model,
        )
    except CatalogProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AiProviderUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SpecGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "spec": spec.model_dump(),
        "provider": provider_name,
        "model": model,
        "catalog_id": request.project_id,
        "verification_status": "ai-generated-not-verified",
    }


# -- My Projects (owner-scoped) -------------------------------------------------

def _own_project_or_404(db: Session, user: User, project_id: int):
    project = studio_service.get_own_project(db, user, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.post("/projects", response_model=UserProjectResponse, status_code=201)
def create_project(
    request: CreateProjectRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = studio_service.create_project(
        db, current_user, request.model_dump(), settings
    )
    return project.to_public_dict()


@router.get("/projects", response_model=list[UserProjectResponse])
def list_my_projects(
    status: ProjectStatus | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    return [p.to_public_dict() for p in studio_service.list_projects(db, current_user, status)]


@router.get("/projects/{project_id}", response_model=UserProjectResponse)
def get_my_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    return _own_project_or_404(db, current_user, project_id).to_public_dict()


@router.patch("/projects/{project_id}", response_model=UserProjectResponse)
def update_my_project(
    project_id: int,
    request: UpdateProjectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _own_project_or_404(db, current_user, project_id)
    updated = studio_service.update_project(
        db, project, request.model_dump(exclude_none=True)
    )
    return updated.to_public_dict()


@router.delete("/projects/{project_id}", status_code=204)
def delete_my_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    project = _own_project_or_404(db, current_user, project_id)
    studio_service.delete_project(db, project)
