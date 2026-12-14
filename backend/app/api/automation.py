"""n8n automation routes (authenticated).

The webhook URL/secret stay in backend env vars; responses contain only
configuration + host + real test results — never the webhook URL path
or any credential.
"""

from fastapi import APIRouter, Depends

from app.api.auth import get_current_user
from app.automation import service as automation_service
from app.core.config import Settings, get_settings
from app.models.user import User
from app.schemas.automation import N8nStatusResponse, N8nTestResponse

router = APIRouter(prefix="/automation/n8n", tags=["n8n Automation"])


@router.get("/status", response_model=N8nStatusResponse)
def n8n_status(
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
) -> dict:
    return automation_service.get_status(settings)


@router.post("/test", response_model=N8nTestResponse)
def n8n_test(
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
) -> dict:
    return automation_service.test_connection(settings)
