from fastapi import APIRouter

from jotelulu_javier.api.schemas import HealthResponse
from jotelulu_javier.db.connection import get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    db_status = "connected"
    try:
        async with get_db() as db:
            await db.execute("SELECT 1")
    except Exception:
        db_status = "error"

    return HealthResponse(status="ok", db=db_status, collector="running")
