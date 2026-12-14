"""YouTube Tutorial Search service (no YouTube Data API, no scraping).

The backend builds a YouTube Search URL from the student's topic,
language (English/Marathi/Hindi), and difficulty level. Students open
the results on youtube.com in a new browser tab — results are provided
by YouTube Search itself. Nothing is scraped, embedded, proxied, or
fetched from YouTube, and no API key or paid service is required.
"""

import re
from urllib.parse import urlencode

YOUTUBE_SEARCH_BASE_URL = "https://www.youtube.com/results"
_YOUTUBE_SEARCH_PROVIDER = "YouTube Search"

# Appended to the query for Marathi/Hindi searches (English needs none).
_LANGUAGE_QUERY_TERMS = {
    "en": "",
    "mr": "मराठी",
    "hi": "हिंदी",
}

# Difficulty phrases localized per search language.
_DIFFICULTY_QUERY_TERMS = {
    "en": {
        "Beginner": "beginner tutorial",
        "Intermediate": "tutorial",
        "Advanced": "advanced tutorial",
    },
    "mr": {
        "Beginner": "प्रारंभिक ट्यूटोरियल",
        "Intermediate": "ट्यूटोरियल",
        "Advanced": "प्रगत ट्यूटोरियल",
    },
    "hi": {
        "Beginner": "शुरुआती ट्यूटोरियल",
        "Intermediate": "ट्यूटोरियल",
        "Advanced": "उन्नत ट्यूटोरियल",
    },
}


def build_search_query(
    topic: str,
    language: str = "en",
    difficulty: str | None = None,
) -> str:
    """Build the YouTube search query text for a topic/filters."""
    clean_topic = re.sub(r"\s+", " ", topic).strip()
    terms = [clean_topic]

    language_term = _LANGUAGE_QUERY_TERMS.get(language, "")
    if language_term:
        terms.append(language_term)

    if difficulty:
        terms.append(_DIFFICULTY_QUERY_TERMS[language][difficulty])

    return " ".join(term for term in terms if term)


def build_youtube_search_url(
    topic: str,
    language: str = "en",
    difficulty: str | None = None,
) -> tuple[str, str]:
    """Return (query, youtube_url) for the given search request."""
    query = build_search_query(topic=topic, language=language, difficulty=difficulty)
    youtube_url = f"{YOUTUBE_SEARCH_BASE_URL}?{urlencode({'search_query': query})}"
    return query, youtube_url


def search_tutorials(
    *,
    topic: str,
    language: str = "en",
    difficulty: str | None = None,
) -> dict:
    """Generate a YouTube Search link for the request (no API call)."""
    query, youtube_url = build_youtube_search_url(
        topic=topic, language=language, difficulty=difficulty
    )
    return {
        "provider": _YOUTUBE_SEARCH_PROVIDER,
        "mode": "youtube_search_link",
        "message": f"Results are provided by YouTube Search for '{query}'.",
        "query": query,
        "youtube_url": youtube_url,
    }
