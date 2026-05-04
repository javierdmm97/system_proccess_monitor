import time

import aiosqlite
import pytest
import pytest_asyncio

from jotelulu_javier.db.migrations import run_migrations


@pytest_asyncio.fixture
async def db():
    """In-memory SQLite DB with schema applied."""
    async with aiosqlite.connect(":memory:") as conn:
        conn.row_factory = aiosqlite.Row
        await conn.executescript(
            "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;"
        )
        await run_migrations(conn)
        yield conn


@pytest.fixture
def now_ts() -> int:
    return int(time.time())


@pytest.fixture
def sample_snapshot(now_ts):
    return {
        "ts": now_ts,
        "cpu_user_pct": 10.0,
        "cpu_system_pct": 5.0,
        "cpu_iowait_pct": 1.0,
        "cpu_softirq_pct": 0.5,
        "cpu_total_pct": 16.5,
        "irqs_per_sec": 1000.0,
        "ctx_switches_s": 5000.0,
        "load_avg_1m": 15.0,
        "ram_total_bytes": 16_000_000_000,
        "ram_used_bytes": 8_000_000_000,
        "processes_run": 3,
        "processes_disk": 1,
    }
