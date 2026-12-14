"""Business logic for project recommendations.

Bridges the API schemas and the Python ML engine in `app.ml`.
The recommender (and its TF-IDF matrix) is built once and reused.
"""

from functools import lru_cache

from app.ml.recommender import ProjectRecommender
from app.schemas.recommendation import ProjectRecommendationRequest


@lru_cache
def get_recommender() -> ProjectRecommender:
    return ProjectRecommender()


def recommend_projects(request: ProjectRecommendationRequest) -> dict:
    recommender = get_recommender()
    recommendations = recommender.recommend(
        interests=request.interests,
        skills=request.skills,
        preferred_difficulty=request.preferred_difficulty,
        limit=request.limit,
    )
    return {
        "dataset_status": "sample",
        "dataset_notice": recommender.dataset_notice,
        "recommendations": recommendations,
    }
