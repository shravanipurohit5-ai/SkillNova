"""n8n webhook integration (server-side only).

The webhook URL (and optional shared secret) live in backend env vars
(``SKILLNOVA_N8N_WEBHOOK_URL`` / ``SKILLNOVA_N8N_WEBHOOK_SECRET``) and are
never returned to the frontend — status responses expose only the host.
Nothing is reported as connected until a real HTTP test succeeds.
"""

import json
import logging
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse

from app.core.config import Settings

logger = logging.getLogger(__name__)


def _configured_url(settings: Settings) -> str:
    return (settings.n8n_webhook_url or "").strip()


def webhook_host(settings: Settings) -> str | None:
    url = _configured_url(settings)
    if not url:
        return None
    host = urlparse(url).hostname
    return host  # host only — never the path (may contain a webhook id)


def is_configured(settings: Settings) -> bool:
    return bool(_configured_url(settings))


def get_status(settings: Settings) -> dict:
    configured = is_configured(settings)
    if configured:
        message = (
            "An n8n webhook URL is configured on the server. "
            "Use Test Connection to verify it actually responds."
        )
    else:
        message = (
            "n8n is not configured yet. Set SKILLNOVA_N8N_WEBHOOK_URL in "
            "the backend .env (an http(s) webhook URL from your n8n "
            "Webhook node) and restart the backend."
        )
    return {
        "configured": configured,
        "webhook_host": webhook_host(settings),
        "connected": None,  # not tested in this request — never assumed
        "message": message,
    }


def _post(settings: Settings, payload: dict) -> dict:
    url = _configured_url(settings)
    if not url:
        return {
            "configured": False,
            "connected": False,
            "status_code": None,
            "message": (
                "n8n webhook is not configured on the server "
                "(SKILLNOVA_N8N_WEBHOOK_URL is empty), so nothing was sent."
            ),
        }
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if settings.n8n_webhook_secret.strip():
        headers["X-SkillNova-Secret"] = settings.n8n_webhook_secret.strip()
    request = Request(url, data=data, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=settings.n8n_timeout_seconds) as response:
            status = response.status
        connected = 200 <= status < 300
        return {
            "configured": True,
            "connected": connected,
            "status_code": status,
            "message": (
                "n8n webhook responded successfully."
                if connected
                else f"n8n webhook responded with HTTP {status}."
            ),
        }
    except HTTPError as exc:
        return {
            "configured": True,
            "connected": False,
            "status_code": exc.code,
            "message": (
                f"n8n webhook returned HTTP {exc.code}. Check that the "
                "workflow is active/published in n8n (test webhooks only "
                "listen while you click 'Listen for test event')."
            ),
        }
    except (URLError, TimeoutError, OSError) as exc:
        logger.warning("n8n webhook unreachable: %s", type(exc).__name__)
        return {
            "configured": True,
            "connected": False,
            "status_code": None,
            "message": (
                "Could not reach the n8n webhook (connection failed or "
                "timed out). Check the URL, that n8n is running, and that "
                "the workflow is active."
            ),
        }


def test_connection(settings: Settings) -> dict:
    """Real connection test: POSTs a skillnova.test event to the webhook."""
    return _post(
        settings,
        {
            "event": "skillnova.test",
            "source": "SkillNova AI",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"message": "SkillNova AI n8n connection test"},
        },
    )


def post_event(settings: Settings, event: str, data: dict) -> dict:
    """Fire-and-forget event delivery (project_created, spec_generated...).

    Failures are logged, never raised — automations must not break the
    request that triggered them. Returns the delivery result dict.
    """
    result = _post(
        settings,
        {
            "event": event,
            "source": "SkillNova AI",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data,
        },
    )
    if result["configured"] and not result["connected"]:
        logger.warning("n8n event %s not delivered: %s", event, result["message"])
    return result
