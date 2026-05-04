import time

from jotelulu_javier.db.repositories.event_logs import (
    insert_event,
    insert_event_batch,
    query_recent_events,
)
from jotelulu_javier.db.repositories.peaks import (
    count_peaks,
    insert_peak,
    query_top_peaks,
)
from jotelulu_javier.db.repositories.processes import (
    insert_interrupt_sources,
    insert_process_batch,
    query_top_interrupt_sources,
    query_top_processes,
)
from jotelulu_javier.db.repositories.snapshots import (
    count_all_samples,
    insert_snapshot,
    query_latest_snapshot,
    query_snapshots,
)


class TestSnapshotRepository:
    async def test_count_empty_db(self, db):
        assert await count_all_samples(db) == 0

    async def test_insert_and_count(self, db, sample_snapshot):
        await insert_snapshot(db, sample_snapshot)
        assert await count_all_samples(db) == 1

    async def test_query_latest_empty_returns_none(self, db):
        assert await query_latest_snapshot(db) is None

    async def test_query_latest_returns_most_recent(self, db, sample_snapshot):
        old = {
            **sample_snapshot,
            "ts": sample_snapshot["ts"] - 100,
            "cpu_total_pct": 5.0,
        }
        await insert_snapshot(db, old)
        await insert_snapshot(db, sample_snapshot)
        latest = await query_latest_snapshot(db)
        assert latest is not None
        assert latest["ts"] == sample_snapshot["ts"]

    async def test_query_snapshots_since_filters(self, db, sample_snapshot):
        old = {**sample_snapshot, "ts": sample_snapshot["ts"] - 200}
        await insert_snapshot(db, old)
        await insert_snapshot(db, sample_snapshot)
        results = await query_snapshots(db, since_ts=sample_snapshot["ts"] - 10)
        assert len(results) == 1
        assert results[0]["ts"] == sample_snapshot["ts"]

    async def test_query_snapshots_empty_returns_empty_list(self, db):
        results = await query_snapshots(db, since_ts=int(time.time()), interval="1m")
        assert results == []


class TestProcessRepository:
    async def test_insert_and_query_top(self, db, now_ts):
        procs = [
            {
                "pid": 1,
                "name": "chrome.exe",
                "cpu_pct": 20.0,
                "ram_bytes": 512_000_000,
                "threads": 10,
                "status": "running",
            },
            {
                "pid": 2,
                "name": "python.exe",
                "cpu_pct": 5.0,
                "ram_bytes": 100_000_000,
                "threads": 4,
                "status": "running",
            },
        ]
        await insert_process_batch(db, now_ts, procs)
        results = await query_top_processes(db, since_ts=now_ts - 10, limit=10)
        assert len(results) == 2
        assert results[0]["name"] == "chrome.exe"

    async def test_top_processes_empty(self, db, now_ts):
        results = await query_top_processes(db, since_ts=now_ts, limit=10)
        assert results == []

    async def test_interrupt_sources_insert_and_query(self, db, now_ts):
        sources = [
            {"source_name": "HID-compliant driver", "count": 500},
            {"source_name": "ACPI", "count": 200},
        ]
        await insert_interrupt_sources(db, now_ts, sources)
        results = await query_top_interrupt_sources(db, since_ts=now_ts - 10, limit=5)
        assert len(results) == 2
        assert results[0]["source_name"] == "HID-compliant driver"


class TestPeaksRepository:
    async def test_count_peaks_empty(self, db):
        assert await count_peaks(db) == 0

    async def test_insert_and_query_peaks(self, db, now_ts):
        peak = {
            "ts": now_ts,
            "cpu_pct": 45.0,
            "pid": 123,
            "proc_name": "stress.exe",
            "duration_s": 2.0,
        }
        await insert_peak(db, peak)
        results = await query_top_peaks(db, threshold=3.0, limit=10)
        assert len(results) == 1
        assert results[0]["cpu_pct"] == 45.0

    async def test_threshold_filters_below(self, db, now_ts):
        await insert_peak(
            db,
            {
                "ts": now_ts,
                "cpu_pct": 1.0,
                "pid": None,
                "proc_name": None,
                "duration_s": 0,
            },
        )
        results = await query_top_peaks(db, threshold=3.0)
        assert results == []

    async def test_peaks_sorted_descending(self, db, now_ts):
        for pct in [10.0, 50.0, 25.0]:
            await insert_peak(
                db,
                {
                    "ts": now_ts,
                    "cpu_pct": pct,
                    "pid": None,
                    "proc_name": None,
                    "duration_s": 0,
                },
            )
        results = await query_top_peaks(db, threshold=3.0, limit=10)
        assert results[0]["cpu_pct"] == 50.0


class TestEventLogsRepository:
    async def test_insert_and_query_event(self, db, now_ts):
        entry = {
            "ts": now_ts,
            "source": "System",
            "event_id": 7036,
            "level": "Information",
            "message": "Service started",
        }
        await insert_event(db, entry)
        results = await query_recent_events(db, since_ts=now_ts - 10)
        assert len(results) == 1
        assert results[0]["source"] == "System"

    async def test_query_events_empty(self, db, now_ts):
        results = await query_recent_events(db, since_ts=now_ts)
        assert results == []

    async def test_insert_batch(self, db, now_ts):
        entries = [
            {
                "ts": now_ts,
                "source": "Security",
                "event_id": 4624,
                "level": "Information",
                "message": "Logon",
            },
            {
                "ts": now_ts + 1,
                "source": "Application",
                "event_id": 1000,
                "level": "Error",
                "message": "Crash",
            },
        ]
        await insert_event_batch(db, entries)
        results = await query_recent_events(db, since_ts=now_ts - 10)
        assert len(results) == 2
