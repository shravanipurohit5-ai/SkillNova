"""Request/response contracts for the project recommendation endpoint."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Difficulty = Literal["Beginner", "Intermediate", "Advanced"]


class ProjectRecommendationRequest(BaseModel):
    interests: str = Field(default="", max_length=500)
    skills: list[str] = Field(default_factory=list, max_length=20)
    preferred_difficulty: Difficulty | None = None
    limit: int = Field(default=5, ge=1, le=10)

    @field_validator("skills", mode="before")
    @classmethod
    def _clean_skills(cls, value):
        if not isinstance(value, list):
            return value
        cleaned: list[str] = []
        seen: set[str] = set()
        for item in value:
            if not isinstance(item, str):
                continue
            term = item.strip()
            key = term.lower()
            if term and key not in seen:
                seen.add(key)
                cleaned.append(term)
        return cleaned

    @model_validator(mode="after")
    def _require_profile_input(self):
        if not self.interests.strip() and not self.skills:
            raise ValueError("Provide interests text and/or at least one skill.")
        return self


class ProjectRecommendationItem(BaseModel):
    title: str
    description: str
    category: str
    difficulty: str
    required_skills: list[str]
    technologies: list[str]
    score: float
    match_reasons: list[str]


class ProjectRecommendationResponse(BaseModel):
    dataset_status: Literal["sample"] = "sample"
    dataset_notice: str
    recommendations: list[ProjectRecommendationItem]
