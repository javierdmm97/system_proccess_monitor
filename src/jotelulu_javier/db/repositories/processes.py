from typing import Any

import aiosqlite


async def insert_process_batch(
    db: aiosqlite.Connection,
    ts: int,
    rows: list[dict[str, Any]],
) -> None:
    await db.executemany(
        """
        INSERT INTO process_samples (ts, pid, name, cpu_pct, ram_bytes, threads, status)
        VALUES (?,?,?,?,?,?,?)
        """,
        [
            (
                ts,
                r["pid"],
                r["name"],
                r["cpu_pct"],
                r["ram_bytes"],
                r["threads"],
                r["status"],
            )
            for r in rows
        ],
    )
    await db.commit()


async def query_top_processes(
    db: aiosqlite.Connection,
    since_ts: int,
    limit: int = 10,
) -> list[dict[str, Any]]:
    async with db.execute(
        """
        SELECT name, pid, AVG(cpu_pct) AS avg_cpu_pct, AVG(ram_bytes) AS avg_ram_bytes,
               MAX(threads) AS max_threads, status
        FROM process_samples
        WHERE ts >= ?
        GROUP BY name, pid
        ORDER BY avg_cpu_pct DESC
        LIMIT ?
        """,
        (since_ts, limit),
    ) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def insert_interrupt_sources(
    db: aiosqlite.Connection,
    ts: int,
    sources: list[dict[str, Any]],
) -> None:
    await db.executemany(
        "INSERT INTO interrupt_sources (ts, source_name, count) VALUES (?,?,?)",
        [(ts, s["source_name"], s["count"]) for s in sources],
    )
    await db.commit()


async def query_top_interrupt_sources(
    db: aiosqlite.Connection,
    since_ts: int,
    limit: int = 5,
) -> list[dict[str, Any]]:
    async with db.execute(
        """
        SELECT source_name, SUM(count) AS total_count
        FROM interrupt_sources
        WHERE ts >= ?
        GROUP BY source_name
        ORDER BY total_count DESC
        LIMIT ?
        """,
        (since_ts, limit),
    ) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
