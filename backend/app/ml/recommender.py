"""Content-based student project recommendation engine (Python only).

Approach
--------
1. Each project is turned into a text document (title, category,
   difficulty, skills, technologies, description).
2. A TF-IDF vectorizer is fitted on those documents (Scikit-learn).
3. The student profile (free-text interests + skills) is transformed
   into the same TF-IDF space and cosine similarity ranks projects.
4. The content score is blended with two computed components:
   required-skill overlap and preferred-difficulty fit.
5. Human-readable reasons are generated from the actual overlaps.

Nothing is hardcoded per student/profile: every score and reason is
computed at request time from the dataset in `sample_projects.py`.
Data handling uses Pandas (dataset validation) and NumPy (scoring).
"""

import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.sample_projects import SAMPLE_DATASET_NOTICE, SAMPLE_PROJECTS

_DIFFICULTY_LEVELS = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}
# Difficulty-fit score by (project level - preferred level).
_DIFFICULTY_FIT = {-2: 0.45, -1: 0.65, 0: 1.0, 1: 0.35, 2: 0.15}
_REQUIRED_COLUMNS = ["title", "category", "difficulty", "required_skills", "technologies", "description"]
_TOKEN_RE = re.compile(r"[a-z0-9+#.\-]+")


def _normalize_term(term: str) -> str:
    return re.sub(r"\s+", " ", term.strip().lower())


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower())) - ENGLISH_STOP_WORDS


class ProjectRecommender:
    """Recommend sample projects for a student profile."""

    dataset_notice = SAMPLE_DATASET_NOTICE

    def __init__(self, projects: list[dict] | None = None) -> None:
        self._df = pd.DataFrame(projects if projects is not None else SAMPLE_PROJECTS)
        missing = [c for c in _REQUIRED_COLUMNS if c not in self._df.columns]
        if missing:
            raise ValueError(f"Project dataset is missing columns: {missing}")

        self._projects: list[dict] = self._df.to_dict("records")
        self._skills_by_title = {
            p["title"]: {_normalize_term(s) for s in p["required_skills"]}
            for p in self._projects
        }
        self._tokens_by_title = {
            p["title"]: _tokens(self._document_text(p)) for p in self._projects
        }

        self._vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self._matrix = self._vectorizer.fit_transform(
            [self._document_text(p) for p in self._projects]
        )

    @staticmethod
    def _document_text(project: dict) -> str:
        # Title is repeated to weight it more heavily than body text.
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

    def recommend(
        self,
        interests: str = "",
        skills: list[str] | None = None,
        preferred_difficulty: str | None = None,
        limit: int = 5,
    ) -> list[dict]:
        student_skills = {_normalize_term(s) for s in (skills or []) if s.strip()}
        query_text = " ".join([interests or "", " ".join(sorted(student_skills))]).strip()
        if not query_text:
            raise ValueError("Provide interests text and/or at least one skill.")

        query_matrix = self._vectorizer.transform([query_text])
        content_scores = cosine_similarity(query_matrix, self._matrix)[0]
        interest_tokens = _tokens(interests or "")

        results: list[dict] = []
        for idx, project in enumerate(self._projects):
            title = project["title"]
            content_score = float(content_scores[idx])

            required = self._skills_by_title[title]
            matched_skills = sorted(required & student_skills)
            skill_score = len(matched_skills) / len(required) if required else 0.0

            if preferred_difficulty is None:
                # No difficulty preference: content + skills only.
                final_score = 0.75 * content_score + 0.25 * skill_score
            else:
                level_delta = _DIFFICULTY_LEVELS[project["difficulty"]] - _DIFFICULTY_LEVELS[
                    preferred_difficulty
                ]
                difficulty_score = _DIFFICULTY_FIT[level_delta]
                final_score = (
                    0.60 * content_score + 0.25 * skill_score + 0.15 * difficulty_score
                )

            reasons = self._build_reasons(
                project=project,
                content_score=content_score,
                matched_skills=matched_skills,
                interest_tokens=interest_tokens,
                preferred_difficulty=preferred_difficulty,
            )

            results.append(
                {
                    "title": title,
                    "description": project["description"],
                    "category": project["category"],
                    "difficulty": project["difficulty"],
                    "required_skills": list(project["required_skills"]),
                    "technologies": list(project["technologies"]),
                    "score": round(float(np.clip(final_score, 0.0, 1.0)), 4),
                    "match_reasons": reasons,
                }
            )

        results.sort(key=lambda r: (-r["score"], r["title"]))
        return results[:limit]

    def _build_reasons(
        self,
        *,
        project: dict,
        content_score: float,
        matched_skills: list[str],
        interest_tokens: set[str],
        preferred_difficulty: str | None,
    ) -> list[str]:
        reasons: list[str] = []

        if matched_skills:
            reasons.append(
                "Matches your skills: " + ", ".join(s.title() for s in matched_skills) + "."
            )

        overlapping = sorted(interest_tokens & self._tokens_by_title[project["title"]])
        if overlapping:
            reasons.append(
                "Relevant to your interests: " + ", ".join(overlapping[:4]) + "."
            )

        if content_score >= 0.05:
            reasons.append(f"Content similarity {content_score:.0%} with your profile.")

        if preferred_difficulty is not None:
            if project["difficulty"] == preferred_difficulty:
                reasons.append(f"At your preferred {preferred_difficulty} level.")
            elif _DIFFICULTY_LEVELS[project["difficulty"]] < _DIFFICULTY_LEVELS[
                preferred_difficulty
            ]:
                reasons.append(
                    f"An easier {project['difficulty']} step before {preferred_difficulty} work."
                )
            else:
                reasons.append(
                    f"One step above your preferred level ({project['difficulty']})."
                )

        if not reasons:
            reasons.append("Closest available match from the sample catalog for your profile.")
        return reasons
