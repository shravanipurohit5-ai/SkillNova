"""Shared response schemas used across the API."""

from typing import Any

from pydantic import BaseModel


class RootResponse(BaseModel):
    service: str
    message: str
    tagline: str


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
