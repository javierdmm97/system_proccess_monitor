from typing import Any

import aiosqlite

_BUCKET_SECONDS: dict[str, int] = {
    "1m": 1,
    "5m": 1,
    "15m": 10,
    "30m": 10,
    "1h": 60,
    "6h": 60,
    "24h": 300,
    "7d": 3600,
    "30d": 3600,
}


async def insert_snapshot(db: aiosqlite.Connection, row: dict[str, Any]) -> None:
    await db.execute(
        """
        INSERT INTO cpu_snapshots
            (ts, cpu_user_pct, cpu_system_pct, cpu_iowait_pct, cpu_softirq_pct,
             cpu_total_pct, irqs_per_sec, ctx_switches_s, load_avg_1m,
             ram_total_bytes, ram_used_bytes, processes_run, processes_disk)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            row["ts"],
            row["cpu_user_pct"],
            row["cpu_system_pct"],
            row["cpu_iowait_pct"],
            row["cpu_softirq_pct"],
            row["cpu_total_pct"],
            row["irqs_per_sec"],
            row["ctx_switches_s"],
            row["load_avg_1m"],
            row["ram_total_bytes"],
            row["ram_used_bytes"],
            row["processes_run"],
            row["processes_disk"],
        ),
    )
    await db.commit()


async def query_latest_snapshot(db: aiosqlite.Connection) -> dict[str, Any] | None:
    async with db.execute(
        "SELECT * FROM cpu_snapshots ORDER BY ts DESC LIMIT 1"
    ) as cursor:
        row = await cursor.fetchone()
        return dict(row) if row else None


async def query_snapshots(
    db: aiosqlite.Connection,
    since_ts: int,
    interval: str = "5m",
) -> list[dict[str, Any]]:
    bucket = _BUCKET_SECONDS.get(interval, 1)
    if bucket <= 1:
        async with db.execute(
            "SELECT * FROM cpu_snapshots WHERE ts >= ? ORDER BY ts ASC",
            (since_ts,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

    async with db.execute(
        """
        SELECT
            (ts / ?) * ? AS ts,
            AVG(cpu_user_pct)    AS cpu_user_pct,
            AVG(cpu_system_pct)  AS cpu_system_pct,
            AVG(cpu_iowait_pct)  AS cpu_iowait_pct,
            AVG(cpu_softirq_pct) AS cpu_softirq_pct,
            AVG(cpu_total_pct)   AS cpu_total_pct,
            AVG(irqs_per_sec)    AS irqs_per_sec,
            AVG(ctx_switches_s)  AS ctx_switches_s,
            AVG(load_avg_1m)     AS load_avg_1m,
            MAX(ram_total_bytes) AS ram_total_bytes,
            AVG(ram_used_bytes)  AS ram_used_bytes,
            SUM(processes_run)   AS processes_run,
            SUM(processes_disk)  AS processes_disk
        FROM cpu_snapshots
        WHERE ts >= ?
        GROUP BY (ts / ?)
        ORDER BY ts ASC
        """,
        (bucket, bucket, since_ts, bucket),
    ) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def count_all_samples(db: aiosqlite.Connection) -> int:
    async with db.execute("SELECT COUNT(*) FROM cpu_snapshots") as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0
