"""Project recommendation routes (Python ML behind a thin handler)."""

from fastapi import APIRouter

from app.schemas.recommendation import (
    ProjectRecommendationRequest,
    ProjectRecommendationResponse,
)
from app.services import recommendation_service

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.post("/projects", response_model=ProjectRecommendationResponse)
def recommend_projects(request: ProjectRecommendationRequest) -> dict:
    return recommendation_service.recommend_projects(request)
