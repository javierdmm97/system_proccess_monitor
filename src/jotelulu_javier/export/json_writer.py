"""Stream CPU history as a JSON download."""

import json
import time
from typing import AsyncIterator

from jotelulu_javier.api.schemas import IntervalEnum
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.snapshots import query_snapshots


async def generate_json(interval: IntervalEnum) -> AsyncIterator[str]:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        points = await query_snapshots(db, since_ts=since_ts, interval=interval.value)

    payload = {
        "exported_at": int(time.time()),
        "interval": interval.value,
        "count": len(points),
        "points": [dict(p) for p in points],
    }
    yield json.dumps(payload, indent=2)
