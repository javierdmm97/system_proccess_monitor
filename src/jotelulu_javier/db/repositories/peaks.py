from typing import Any

import aiosqlite


async def insert_peak(db: aiosqlite.Connection, peak: dict[str, Any]) -> None:
    await db.execute(
        """
        INSERT INTO cpu_peaks (ts, cpu_pct, pid, proc_name, duration_s)
        VALUES (?,?,?,?,?)
        """,
        (
            peak["ts"],
            peak["cpu_pct"],
            peak.get("pid"),
            peak.get("proc_name"),
            peak.get("duration_s", 0),
        ),
    )
    await db.commit()


async def query_top_peaks(
    db: aiosqlite.Connection,
    threshold: float = 3.0,
    limit: int = 10,
) -> list[dict[str, Any]]:
    async with db.execute(
        """
        SELECT * FROM cpu_peaks
        WHERE cpu_pct >= ?
        ORDER BY cpu_pct DESC
        LIMIT ?
        """,
        (threshold, limit),
    ) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def count_peaks(db: aiosqlite.Connection, threshold: float = 3.0) -> int:
    async with db.execute(
        "SELECT COUNT(*) FROM cpu_peaks WHERE cpu_pct >= ?",
        (threshold,),
    ) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0
