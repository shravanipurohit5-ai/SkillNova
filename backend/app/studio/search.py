"""Natural-language search over the sample catalog with hard filters.

Relevance uses the same TF-IDF + cosine approach as the recommender
(``app.ml.recommender``), fitted once. Category / difficulty / technology
are exact filters applied on top of the ranking, so budget-style queries
like "python project for beginners" and strict filter browsing both work.
"""

from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.studio import catalog


class CatalogSearch:
    def __init__(self) -> None:
        self._projects = catalog.list_projects()
        self._vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        self._matrix = self._vectorizer.fit_transform(
            [self._document_text(p) for p in self._projects]
        )

    @staticmethod
    def _document_text(project: dict) -> str:
        return " ".join(
            [
                project["title"],
                project["title"],
                project["category"],
                project["difficulty"],
                " ".join(project["required_skills"]),
                " ".join(project["technologies"]),
                project["description"],
            ]
        )

    @staticmethod
    def _matches(project: dict, category, difficulty, technology) -> bool:
        if category and project["category"].lower() != category.strip().lower():
            return False
        if difficulty and project["difficulty"].lower() != difficulty.strip().lower():
            return False
        if technology:
            wanted = technology.strip().lower()
            if not any(wanted == t.lower() or wanted in t.lower() for t in project["technologies"]):
                return False
        return True

    def search(
        self,
        *,
        query: str = "",
        category: str | None = None,
        difficulty: str | None = None,
        technology: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        query = (query or "").strip()
        if query:
            scores = cosine_similarity(
                self._vectorizer.transform([query]), self._matrix
            )[0]
        else:
            scores = [0.0] * len(self._projects)

        results = []
        for index, project in enumerate(self._projects):
            if not self._matches(project, category, difficulty, technology):
                continue
            results.append(
                {
                    "id": project["id"],
                    "title": project["title"],
                    "description": project["description"],
                    "category": project["category"],
                    "difficulty": project["difficulty"],
                    "required_skills": list(project["required_skills"]),
                    "technologies": list(project["technologies"]),
                    "score": round(float(scores[index]), 4) if query else None,
                }
            )
        if query:
            results.sort(key=lambda r: (-(r["score"] or 0.0), r["title"]))
        return results[: max(1, min(limit, 50))]


@lru_cache
def get_search_index() -> CatalogSearch:
    return CatalogSearch()
