"""Machine-learning package (Python only).

Contents:
- sample_projects: structured SAMPLE project dataset (labelled sample data)
- recommender:     TF-IDF + cosine-similarity recommendation engine
"""

from app.ml.recommender import ProjectRecommender
from app.ml.sample_projects import SAMPLE_DATASET_NOTICE, SAMPLE_PROJECTS

__all__ = ["ProjectRecommender", "SAMPLE_PROJECTS", "SAMPLE_DATASET_NOTICE"]
