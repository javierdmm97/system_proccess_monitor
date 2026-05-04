"""WebSocket endpoint — broadcasts live snapshots to all connected clients."""

import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

# Per-client queues; collector publishes to all via broadcast()
_client_queues: list[asyncio.Queue[dict[str, Any]]] = []


async def broadcast(snapshot: dict[str, Any]) -> None:
    """Called by the collector to push a snapshot to all WS clients."""
    for q in _client_queues:
        try:
            q.put_nowait(snapshot)
        except asyncio.QueueFull:
            try:
                q.get_nowait()
                q.put_nowait(snapshot)
            except Exception:
                pass


async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    client_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=5)
    _client_queues.append(client_queue)
    logger.debug("WS client connected (%d total)", len(_client_queues))
    try:
        while True:
            try:
                snapshot = await asyncio.wait_for(client_queue.get(), timeout=5.0)
                await websocket.send_text(json.dumps(snapshot, default=str))
            except asyncio.TimeoutError:
                try:
                    await websocket.send_text('{"type":"ping"}')
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.debug("WS error: %s", exc)
    finally:
        _client_queues.remove(client_queue)
        logger.debug("WS client disconnected (%d total)", len(_client_queues))
