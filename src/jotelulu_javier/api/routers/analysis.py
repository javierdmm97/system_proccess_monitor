import time

from fastapi import APIRouter, Query

from jotelulu_javier.api.schemas import (
    CauseItem,
    IntervalEnum,
    PeakSchema,
    PeaksResponse,
    SolutionItem,
    SynthesisReport,
)
from jotelulu_javier.core.analyzer import (
    build_synthesis_report,
    detect_top_causes,
    build_recommended_solutions,
)
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.peaks import count_peaks, query_top_peaks
from jotelulu_javier.db.repositories.processes import query_top_processes
from jotelulu_javier.db.repositories.snapshots import query_snapshots

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/peaks", response_model=PeaksResponse)
async def get_peaks(
    limit: int = Query(default=10, ge=1, le=100),
    threshold: float = Query(default=3.0, ge=0.0),
) -> PeaksResponse:
    async with get_db() as db:
        peaks = await query_top_peaks(db, threshold=threshold, limit=limit)
        total = await count_peaks(db, threshold=threshold)
    return PeaksResponse(
        threshold=threshold,
        total_count=total,
        peaks=[
            PeakSchema(
                id=p.get("id"),
                ts=p["ts"],
                cpu_pct=p["cpu_pct"],
                pid=p.get("pid"),
                proc_name=p.get("proc_name"),
                duration_s=p.get("duration_s", 0.0),
            )
            for p in peaks
        ],
    )


@router.get("/report", response_model=SynthesisReport)
async def get_synthesis_report(
    interval: IntervalEnum = Query(default=IntervalEnum.m5),
) -> SynthesisReport:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        snapshots = await query_snapshots(
            db, since_ts=since_ts, interval=interval.value
        )
        top_procs = await query_top_processes(db, since_ts=since_ts, limit=10)
        peaks = await query_top_peaks(db, threshold=3.0, limit=10)
    return build_synthesis_report(snapshots, top_procs, peaks)


@router.get("/causes", response_model=list[CauseItem])
async def get_top_causes(
    interval: IntervalEnum = Query(default=IntervalEnum.m5),
) -> list[CauseItem]:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        snapshots = await query_snapshots(
            db, since_ts=since_ts, interval=interval.value
        )
    ram_total = max((s["ram_total_bytes"] for s in snapshots), default=0)
    return detect_top_causes(snapshots, ram_total)


@router.get("/solutions", response_model=list[SolutionItem])
async def get_solutions(
    interval: IntervalEnum = Query(default=IntervalEnum.m5),
) -> list[SolutionItem]:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        snapshots = await query_snapshots(
            db, since_ts=since_ts, interval=interval.value
        )
    ram_total = max((s["ram_total_bytes"] for s in snapshots), default=0)
    causes = detect_top_causes(snapshots, ram_total)
    return build_recommended_solutions(causes)
