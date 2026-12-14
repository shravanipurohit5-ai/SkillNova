"""Domain errors for Project Studio (mapped to HTTP in app/api/studio.py)."""


class StudioError(Exception):
    """Base class for studio errors."""


class CatalogProjectNotFoundError(StudioError):
    """Unknown sample-catalog project id (404)."""


class SpecGenerationError(StudioError):
    """The AI returned a specification that failed validation (502)."""
