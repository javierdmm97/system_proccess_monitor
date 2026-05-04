"""MCP tool implementations — the actual logic, independent of the transport."""

import time
from typing import Any

from jotelulu_javier.api.schemas import IntervalEnum
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.snapshots import (
    query_latest_snapshot,
    query_snapshots,
)
from jotelulu_javier.db.repositories.processes import query_top_processes
from jotelulu_javier.db.repositories.peaks import query_top_peaks


async def get_system_summary() -> dict[str, Any]:
    """Return the latest system snapshot plus top causes from the analyzer."""
    async with get_db() as db:
        snapshot = await query_latest_snapshot(db)
        procs = await query_top_processes(db, since_ts=int(time.time()) - 60, limit=5)
        peaks = await query_top_peaks(db, limit=3)

    if snapshot is None:
        return {"status": "no_data", "message": "No metrics collected yet"}

    causes: list[dict[str, Any]] = []
    try:
        from jotelulu_javier.core.analyzer import detect_top_causes

        raw_causes = detect_top_causes([snapshot])
        causes = [c.__dict__ if hasattr(c, "__dict__") else dict(c) for c in raw_causes]
    except Exception:
        pass

    ram_pct = 0.0
    if snapshot.get("ram_total_bytes", 0) > 0:
        ram_pct = snapshot["ram_used_bytes"] / snapshot["ram_total_bytes"] * 100

    return {
        "ts": snapshot["ts"],
        "cpu_total_pct": snapshot.get("cpu_total_pct"),
        "cpu_user_pct": snapshot.get("cpu_user_pct"),
        "cpu_system_pct": snapshot.get("cpu_system_pct"),
        "cpu_iowait_pct": snapshot.get("cpu_iowait_pct"),
        "ram_used_pct": round(ram_pct, 2),
        "irqs_per_sec": snapshot.get("irqs_per_sec"),
        "ctx_switches_s": snapshot.get("ctx_switches_s"),
        "load_avg_1m": snapshot.get("load_avg_1m"),
        "top_processes": [dict(p) for p in procs[:5]],
        "top_causes": causes,
        "recent_peaks": [dict(p) for p in peaks],
    }


async def query_history(interval: str = "5m") -> dict[str, Any]:
    """Return aggregated metric history for the given time interval."""
    try:
        iv = IntervalEnum(interval)
    except ValueError:
        return {
            "error": (
                f"Invalid interval '{interval}'."
                " Valid: 1m,5m,15m,30m,1h,6h,24h,7d,30d"
            )
        }

    since_ts = int(time.time()) - iv.to_seconds()
    async with get_db() as db:
        points = await query_snapshots(db, since_ts=since_ts, interval=iv.value)

    return {
        "interval": iv.value,
        "count": len(points),
        "points": [dict(p) for p in points],
    }
