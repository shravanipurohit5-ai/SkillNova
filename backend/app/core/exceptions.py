"""Global exception handlers returning a consistent JSON error format:

    {"success": false, "error": {"code": "...", "message": "...", "details": [...]}}

Internal error details are never exposed to clients.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.common import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


def _error_response(status_code: int, code: str, message: str, details=None) -> JSONResponse:
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=body.model_dump())


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "Request failed."
    code = "not_found" if exc.status_code == 404 else "http_error"
    return _error_response(exc.status_code, code, message)


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Pydantic error dicts may contain non-JSON-serializable values
    # (e.g. the ValueError for a model validator under "ctx"); sanitize.
    safe_details = []
    for error in exc.errors():
        safe_error = {}
        for key, value in error.items():
            if key == "ctx" and isinstance(value, dict):
                safe_error[key] = {ctx_key: str(ctx_value) for ctx_key, ctx_value in value.items()}
            elif isinstance(value, (str, int, float, bool, list, dict)) or value is None:
                safe_error[key] = value
            else:
                safe_error[key] = str(value)
        # Never echo submitted passwords back in validation errors.
        loc = error.get("loc") or ()
        submitted = safe_error.get("input")
        if any(isinstance(part, str) and "password" in part.lower() for part in loc):
            safe_error.pop("input", None)
        elif isinstance(submitted, dict):
            safe_error["input"] = {
                k: v for k, v in submitted.items()
                if not (isinstance(k, str) and "password" in k.lower())
            }
        safe_details.append(safe_error)
    return _error_response(
        status_code=422,
        code="validation_error",
        message="Request validation failed.",
        details=safe_details,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return _error_response(500, "internal_error", "Internal server error.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
