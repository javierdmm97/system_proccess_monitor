"""Fire alert webhooks via HTTP POST (non-blocking)."""

import logging
from typing import Any

logger = logging.getLogger(__name__)

try:
    import httpx

    _HTTPX_AVAILABLE = True
except ImportError:
    _HTTPX_AVAILABLE = False


async def fire_webhook(url: str, payload: dict[str, Any]) -> None:
    if not url or not _HTTPX_AVAILABLE:
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code >= 400:
                logger.warning("Webhook %s returned %d", url, resp.status_code)
    except Exception as exc:
        logger.warning("Webhook delivery failed (%s): %s", url, exc)
