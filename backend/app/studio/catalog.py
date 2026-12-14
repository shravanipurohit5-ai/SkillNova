"""Sample-catalog access for Project Studio.

Wraps ``app.ml.sample_projects.SAMPLE_PROJECTS`` (the existing, clearly
labelled sample dataset) with stable slug ids and detail views. The
recommender and its responses are untouched; this layer is additive.
"""

import re

from app.ml.sample_projects import SAMPLE_DATASET_NOTICE, SAMPLE_PROJECTS

dataset_notice = SAMPLE_DATASET_NOTICE

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(title: str) -> str:
    return _SLUG_RE.sub("-", title.strip().lower()).strip("-")


def _enrich(project: dict) -> dict:
    return {
        **project,
        "id": slugify(project["title"]),
        # Category doubles as the project type in this sample catalog.
        "project_type": project["category"],
    }


PROJECTS: list[dict] = [_enrich(p) for p in SAMPLE_PROJECTS]
_BY_ID: dict[str, dict] = {p["id"]: p for p in PROJECTS}


def list_projects() -> list[dict]:
    return list(PROJECTS)


def get_project(project_id: str) -> dict | None:
    return _BY_ID.get(project_id)


def categories() -> list[str]:
    return sorted({p["category"] for p in PROJECTS})


def technologies() -> list[str]:
    return sorted({t for p in PROJECTS for t in p["technologies"]})
