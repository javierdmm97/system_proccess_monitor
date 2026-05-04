"""Stream CPU history as a CSV download."""

import csv
import datetime
import io
import time
from typing import AsyncIterator

from jotelulu_javier.api.schemas import IntervalEnum
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.snapshots import query_snapshots

_FIELDNAMES = [
    "ts",
    "datetime",
    "cpu_user_pct",
    "cpu_system_pct",
    "cpu_iowait_pct",
    "cpu_softirq_pct",
    "cpu_total_pct",
    "irqs_per_sec",
    "ctx_switches_s",
    "load_avg_1m",
    "ram_total_bytes",
    "ram_used_bytes",
]


async def generate_csv(interval: IntervalEnum) -> AsyncIterator[str]:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=_FIELDNAMES, extrasaction="ignore")
    writer.writeheader()
    yield buf.getvalue()

    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        points = await query_snapshots(db, since_ts=since_ts, interval=interval.value)

    for p in points:
        row = dict(p)
        row["datetime"] = datetime.datetime.fromtimestamp(row["ts"]).isoformat()
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=_FIELDNAMES, extrasaction="ignore")
        writer.writerow(row)
        yield buf.getvalue()
