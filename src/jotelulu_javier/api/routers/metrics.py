import time

from fastapi import APIRouter, Query

from jotelulu_javier.api.schemas import (
    HistoryPoint,
    HistoryResponse,
    IntervalEnum,
    SampleCountResponse,
    SnapshotSchema,
)
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.snapshots import (
    count_all_samples,
    query_latest_snapshot,
    query_snapshots,
)

router = APIRouter(prefix="/api", tags=["metrics"])


@router.get("/metrics/current", response_model=SnapshotSchema | None)
async def get_current_metrics() -> SnapshotSchema | None:
    async with get_db() as db:
        row = await query_latest_snapshot(db)
    if row is None:
        return None
    return SnapshotSchema(**{k: v for k, v in row.items() if k != "id"})


@router.get("/metrics/history", response_model=HistoryResponse)
async def get_metrics_history(
    interval: IntervalEnum = Query(default=IntervalEnum.m5),
) -> HistoryResponse:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        rows = await query_snapshots(db, since_ts=since_ts, interval=interval.value)

    points = [
        HistoryPoint(
            ts=r["ts"],
            cpu_user_pct=r["cpu_user_pct"],
            cpu_system_pct=r["cpu_system_pct"],
            cpu_iowait_pct=r["cpu_iowait_pct"],
            cpu_softirq_pct=r["cpu_softirq_pct"],
            cpu_total_pct=r["cpu_total_pct"],
            irqs_per_sec=r["irqs_per_sec"],
            ctx_switches_s=r["ctx_switches_s"],
            load_avg_1m=r["load_avg_1m"],
            ram_used_bytes=r["ram_used_bytes"],
        )
        for r in rows
    ]
    return HistoryResponse(interval=interval.value, points=points)


@router.get("/stats/sample_count", response_model=SampleCountResponse)
async def get_sample_count() -> SampleCountResponse:
    async with get_db() as db:
        total = await count_all_samples(db)
    return SampleCountResponse(total_samples=total)
