"""Contracts for Project Studio search, AI specifications, and My Projects."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.ai import AiLanguage
from app.schemas.recommendation import Difficulty

ProjectStatus = Literal["saved", "in_progress", "completed"]


class StudioProjectSummary(BaseModel):
    id: str  # catalog slug
    title: str
    description: str
    category: str
    difficulty: str
    required_skills: list[str]
    technologies: list[str]
    score: float | None = None


class StudioProjectDetail(StudioProjectSummary):
    overview: str


class StudioSearchResponse(BaseModel):
    dataset_status: Literal["sample"] = "sample"
    dataset_notice: str
    projects: list[StudioProjectSummary]


# -- AI project specification -------------------------------------------------

class SpecModule(BaseModel):
    name: str
    description: str


class SpecEndpoint(BaseModel):
    method: str
    path: str
    description: str


class ProjectSpec(BaseModel):
    title: str
    summary: str
    category: str
    difficulty: str
    technologies: list[str]
    modules: list[SpecModule]
    entities: list[str]
    endpoints: list[SpecEndpoint]
    folder_structure: list[str]
    dependencies: list[str]
    prerequisites: list[str]
    setup_steps: list[str]
    run_steps: list[str]
    test_steps: list[str]
    assumptions: list[str]


class GenerateSpecRequest(BaseModel):
    project_id: str = Field(..., min_length=1, max_length=120)
    language: AiLanguage = "en"
    model: str | None = Field(default=None, max_length=100)


class GenerateSpecResponse(BaseModel):
    spec: ProjectSpec
    provider: str
    model: str
    catalog_id: str
    # AI-generated content is never presented as verified.
    verification_status: Literal["ai-generated-not-verified"] = (
        "ai-generated-not-verified"
    )


# -- My Projects (per-user) -----------------------------------------------------

class CreateProjectRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    category: str | None = Field(default=None, max_length=80)
    difficulty: Difficulty | None = None
    technologies: list[str] = Field(default_factory=list, max_length=30)
    status: ProjectStatus = "saved"
    source: Literal["catalog", "ai_spec"] = "catalog"
    catalog_id: str | None = Field(default=None, max_length=120)
    spec: dict | None = None

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title must not be blank.")
        return cleaned

    @field_validator("technologies")
    @classmethod
    def _clean_technologies(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value or []:
            term = str(item).strip()
            if term and term.lower() not in [t.lower() for t in cleaned]:
                cleaned.append(term)
        return cleaned


class UpdateProjectRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    status: ProjectStatus | None = None

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title must not be blank.")
        return cleaned

    @model_validator(mode="after")
    def _require_a_field(self) -> "UpdateProjectRequest":
        if self.title is None and self.description is None and self.status is None:
            raise ValueError("Provide at least one field to update.")
        return self


class UserProjectResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str
    category: str | None = None
    difficulty: str | None = None
    technologies: list[str] = Field(default_factory=list)
    status: str
    source: str
    catalog_id: str | None = None
    spec: dict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
