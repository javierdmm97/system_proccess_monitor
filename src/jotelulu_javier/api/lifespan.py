"""FastAPI lifespan: initialises DB, starts collector + background tasks,
handles clean shutdown."""

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from jotelulu_javier.core.collector import broadcast_queue, run_collector
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.migrations import run_migrations

logger = logging.getLogger(__name__)


async def _broadcaster(ws_broadcast_fn: Any) -> None:
    """Reads from collector broadcast_queue and fans out to all WS clients."""
    while True:
        try:
            snapshot = await broadcast_queue.get()
            await ws_broadcast_fn(snapshot)
        except asyncio.CancelledError:
            return
        except Exception as exc:
            logger.debug("Broadcaster error: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    from jotelulu_javier.api.websocket import broadcast as ws_broadcast

    logger.info("Starting System Process Monitor")

    async with get_db() as db:
        await run_migrations(db)

    # Init RAG knowledge base (sync, fast)
    try:
        from jotelulu_javier.ai.rag.seeder import init_rag

        init_rag()
    except Exception as exc:
        logger.warning("RAG init failed (non-fatal): %s", exc)

    # Init AI provider (validates config, logs warnings if misconfigured)
    try:
        from jotelulu_javier.ai.providers.factory import get_provider

        get_provider()
    except Exception as exc:
        logger.warning("AI provider init failed (non-fatal): %s", exc)

    tasks: list[asyncio.Task[None]] = []

    collector_task = asyncio.create_task(run_collector(), name="collector")
    broadcaster_task = asyncio.create_task(
        _broadcaster(ws_broadcast), name="broadcaster"
    )
    tasks.extend([collector_task, broadcaster_task])

    try:
        from jotelulu_javier.retention.cleaner import run_retention_cleaner

        retention_task = asyncio.create_task(
            run_retention_cleaner(), name="retention"
        )
        tasks.append(retention_task)
    except Exception as exc:
        logger.warning("Retention cleaner failed to start (non-fatal): %s", exc)

    app.state.tasks = tasks

    try:
        yield
    finally:
        logger.info("Shutting down")
        for task in tasks:
            task.cancel()
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        except Exception:
            pass
