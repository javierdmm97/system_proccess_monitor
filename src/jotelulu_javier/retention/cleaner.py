"""Background task: prune historical data older than RETENTION_DAYS."""

import asyncio
import logging
import time

from jotelulu_javier.config import settings
from jotelulu_javier.db.connection import get_db

logger = logging.getLogger(__name__)

_TABLES = [
    "cpu_snapshots",
    "cpu_cores",
    "process_samples",
    "interrupt_sources",
    "cpu_peaks",
    "windows_events",
]

_INTERVAL_S = 3600  # run every hour


async def _prune_once() -> None:
    if settings.retention_days <= 0:
        return
    cutoff = int(time.time()) - settings.retention_days * 86400
    total = 0
    async with get_db() as db:
        for table in _TABLES:
            cursor = await db.execute(f"DELETE FROM {table} WHERE ts < ?", (cutoff,))
            total += cursor.rowcount
        await db.commit()
    if total:
        logger.info(
            "Retention pruned %d rows older than %d days",
            total,
            settings.retention_days,
        )


async def run_retention_cleaner() -> None:
    """Periodic retention cleanup task — runs until cancelled."""
    while True:
        try:
            await _prune_once()
        except asyncio.CancelledError:
            return
        except Exception as exc:
            logger.warning("Retention cleaner error: %s", exc)
        await asyncio.sleep(_INTERVAL_S)
