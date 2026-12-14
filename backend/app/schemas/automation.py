"""Contracts for the n8n automation status/test endpoints.

Responses deliberately contain no webhook URL or secret — only whether
a webhook is configured, its host, and (after a real test) whether the
connection succeeded.
"""

from pydantic import BaseModel


class N8nStatusResponse(BaseModel):
    configured: bool
    webhook_host: str | None = None
    # None = not tested yet in this request; never claimed without a test.
    connected: bool | None = None
    message: str


class N8nTestResponse(BaseModel):
    configured: bool
    connected: bool
    status_code: int | None = None
    message: str
