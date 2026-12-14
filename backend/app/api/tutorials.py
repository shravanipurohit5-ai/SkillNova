"""YouTube Tutorial Search routes (thin handler over youtube_service).

Generates a YouTube Search URL for the requested topic/filters.
No YouTube Data API call, no scraping, and no API key are involved —
results are provided by YouTube Search when the student opens the link.
"""

from fastapi import APIRouter, Query

from app.schemas.tutorial import TutorialDifficulty, TutorialLanguage, TutorialSearchResponse
from app.services import youtube_service

router = APIRouter(prefix="/tutorials", tags=["Tutorials"])


@router.get("/search", response_model=TutorialSearchResponse)
def search_tutorials(
    topic: str = Query(..., min_length=2, max_length=100, description="Tutorial topic, e.g. 'python pandas'"),
    language: TutorialLanguage = Query(default="en", description="Search language: en | mr | hi"),
    difficulty: TutorialDifficulty | None = Query(default=None, description="Beginner | Intermediate | Advanced"),
) -> dict:
    return youtube_service.search_tutorials(
        topic=topic,
        language=language,
        difficulty=difficulty,
    )
