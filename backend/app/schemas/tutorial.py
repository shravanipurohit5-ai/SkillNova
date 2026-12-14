"""Request/response contracts for the YouTube Tutorial Search link API."""

from typing import Literal

from pydantic import BaseModel

TutorialLanguage = Literal["en", "mr", "hi"]
TutorialDifficulty = Literal["Beginner", "Intermediate", "Advanced"]


class TutorialSearchResponse(BaseModel):
    provider: Literal["YouTube Search"] = "YouTube Search"
    mode: Literal["youtube_search_link"] = "youtube_search_link"
    message: str
    query: str
    youtube_url: str
