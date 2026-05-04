import time

from fastapi import APIRouter, Query

from jotelulu_javier.api.schemas import InterruptSource, IntervalEnum, ProcessInfo
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.processes import (
    query_top_interrupt_sources,
    query_top_processes,
)

router = APIRouter(prefix="/api/processes", tags=["processes"])


@router.get("/top", response_model=list[ProcessInfo])
async def get_top_processes(
    interval: IntervalEnum = Query(default=IntervalEnum.m1),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[ProcessInfo]:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        rows = await query_top_processes(db, since_ts=since_ts, limit=limit)
    return [
        ProcessInfo(
            pid=r.get("pid"),
            name=r["name"],
            cpu_pct=r["avg_cpu_pct"],
            ram_bytes=r.get("avg_ram_bytes", 0),
            threads=r.get("max_threads", 0),
            status=r.get("status", ""),
        )
        for r in rows
    ]


@router.get("/interrupts", response_model=list[InterruptSource])
async def get_top_interrupt_sources(
    interval: IntervalEnum = Query(default=IntervalEnum.m1),
    limit: int = Query(default=5, ge=1, le=20),
) -> list[InterruptSource]:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        rows = await query_top_interrupt_sources(db, since_ts=since_ts, limit=limit)
    return [
        InterruptSource(source_name=r["source_name"], total_count=r["total_count"])
        for r in rows
    ]
