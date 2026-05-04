"""CSV and JSON export endpoints for metric history."""

import time

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from jotelulu_javier.api.schemas import IntervalEnum
from jotelulu_javier.export.csv_writer import generate_csv
from jotelulu_javier.export.json_writer import generate_json

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/csv")
async def export_csv(
    interval: IntervalEnum = Query(default=IntervalEnum.h1),
) -> StreamingResponse:
    filename = f"metrics_{interval.value}_{int(time.time())}.csv"
    return StreamingResponse(
        generate_csv(interval),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/json")
async def export_json(
    interval: IntervalEnum = Query(default=IntervalEnum.h1),
) -> StreamingResponse:
    filename = f"metrics_{interval.value}_{int(time.time())}.json"
    return StreamingResponse(
        generate_json(interval),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
