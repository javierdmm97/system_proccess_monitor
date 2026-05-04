from typing import Any

import aiosqlite


async def insert_event(db: aiosqlite.Connection, entry: dict[str, Any]) -> None:
    await db.execute(
        """
        INSERT INTO windows_events (ts, source, event_id, level, message)
        VALUES (?,?,?,?,?)
        """,
        (
            entry["ts"],
            entry.get("source", ""),
            entry.get("event_id", 0),
            entry.get("level", "Information"),
            entry.get("message", ""),
        ),
    )
    await db.commit()


async def insert_event_batch(
    db: aiosqlite.Connection,
    entries: list[dict[str, Any]],
) -> None:
    if not entries:
        return
    await db.executemany(
        "INSERT INTO windows_events (ts, source, event_id, level, message)"
        " VALUES (?,?,?,?,?)",
        [
            (
                e["ts"],
                e.get("source", ""),
                e.get("event_id", 0),
                e.get("level", "Information"),
                e.get("message", ""),
            )
            for e in entries
        ],
    )
    await db.commit()


async def query_recent_events(
    db: aiosqlite.Connection,
    since_ts: int,
    limit: int = 50,
) -> list[dict[str, Any]]:
    async with db.execute(
        """
        SELECT * FROM windows_events
        WHERE ts >= ?
        ORDER BY ts DESC
        LIMIT ?
        """,
        (since_ts, limit),
    ) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
