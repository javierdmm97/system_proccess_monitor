import time

from fastapi import APIRouter, Query

from jotelulu_javier.api.schemas import EventSchema, IntervalEnum
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories.event_logs import query_recent_events

router = APIRouter(prefix="/api", tags=["events"])


@router.get("/events", response_model=list[EventSchema])
async def get_events(
    interval: IntervalEnum = Query(default=IntervalEnum.m5),
    limit: int = Query(default=50, ge=1, le=500),
) -> list[EventSchema]:
    since_ts = int(time.time()) - interval.to_seconds()
    async with get_db() as db:
        rows = await query_recent_events(db, since_ts=since_ts, limit=limit)
    return [
        EventSchema(
            id=r.get("id"),
            ts=r["ts"],
            source=r["source"],
            event_id=r["event_id"],
            level=r["level"],
            message=r["message"],
        )
        for r in rows
    ]
