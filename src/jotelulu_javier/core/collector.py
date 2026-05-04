"""Background asyncio task: collects OS metrics every second and persists to DB."""

import asyncio
import logging
import time
from collections import deque
from typing import Any

import psutil

from jotelulu_javier.config import settings
from jotelulu_javier.core import event_log
from jotelulu_javier.core.normalizer import (
    approx_iowait_pct,
    delta_per_second,
    normalize_cpu_percent,
    rolling_avg,
)
from jotelulu_javier.db.connection import get_db
from jotelulu_javier.db.repositories import event_logs as ev_repo
from jotelulu_javier.db.repositories import peaks as peaks_repo
from jotelulu_javier.db.repositories import processes as proc_repo
from jotelulu_javier.db.repositories import snapshots as snap_repo

logger = logging.getLogger(__name__)

_CPU_COUNT = psutil.cpu_count(logical=True) or 1
_LOAD_WINDOW = 60  # samples for 1-minute rolling average

# Module-level broadcast queue: collector writes, WebSocket handler reads
broadcast_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=10)


class _CollectorState:
    __slots__ = (
        "prev_irqs",
        "prev_ctx",
        "prev_disk_read",
        "prev_disk_write",
        "prev_ts",
        "cpu_history",
        "peak_start_ts",
        "peak_start_cpu",
    )

    def __init__(self) -> None:
        self.prev_irqs: int = 0
        self.prev_ctx: int = 0
        self.prev_disk_read: int = 0
        self.prev_disk_write: int = 0
        self.prev_ts: float = time.monotonic()
        self.cpu_history: deque[float] = deque(maxlen=_LOAD_WINDOW)
        self.peak_start_ts: int | None = None
        self.peak_start_cpu: float = 0.0


_state = _CollectorState()


def _collect_once_sync() -> dict[str, Any]:
    """Synchronous psutil collection — runs in thread pool via asyncio.to_thread."""
    now = time.monotonic()
    ts = int(time.time())
    elapsed = max(now - _state.prev_ts, 0.001)

    # CPU mode breakdown
    try:
        cpu_times = psutil.cpu_times_percent(interval=None)
        cpu_user = getattr(cpu_times, "user", 0.0) or 0.0
        cpu_system = getattr(cpu_times, "system", 0.0) or 0.0
        cpu_softirq = getattr(cpu_times, "softirq", 0.0) or 0.0
    except Exception:
        cpu_user = cpu_system = cpu_softirq = 0.0

    # Per-core usage (raw %, not normalized — for heatmap)
    try:
        per_core: list[float] = psutil.cpu_percent(  # type: ignore[arg-type]
            percpu=True, interval=None
        )
    except Exception:
        per_core = [0.0] * _CPU_COUNT

    cpu_total_raw = sum(per_core)
    cpu_total_pct = normalize_cpu_percent(cpu_total_raw, _CPU_COUNT)

    # IRQs and context switches
    try:
        stats = psutil.cpu_stats()
        irqs_per_sec = delta_per_second(stats.interrupts, _state.prev_irqs, elapsed)
        ctx_per_sec = delta_per_second(stats.ctx_switches, _state.prev_ctx, elapsed)
        _state.prev_irqs = stats.interrupts
        _state.prev_ctx = stats.ctx_switches
    except Exception:
        irqs_per_sec = ctx_per_sec = 0.0

    # IO Wait approximation
    try:
        disk = psutil.disk_io_counters()
        io_wait = approx_iowait_pct(
            disk.read_bytes - _state.prev_disk_read,
            disk.write_bytes - _state.prev_disk_write,
            elapsed,
        )
        _state.prev_disk_read = disk.read_bytes
        _state.prev_disk_write = disk.write_bytes
    except Exception:
        io_wait = 0.0

    # RAM
    try:
        mem = psutil.virtual_memory()
        ram_total = mem.total
        ram_used = mem.used
    except Exception:
        ram_total = ram_used = 0

    # Processes
    processes_run = processes_disk = 0
    top_procs: list[dict[str, Any]] = []
    try:
        all_procs = []
        for proc in psutil.process_iter(
            ["pid", "name", "cpu_percent", "memory_info", "num_threads", "status"]
        ):
            try:
                info = proc.info
                raw_cpu = info.get("cpu_percent") or 0.0
                norm_cpu = normalize_cpu_percent(raw_cpu, _CPU_COUNT)
                mem_info = info.get("memory_info")
                ram_bytes = mem_info.rss if mem_info else 0
                status = info.get("status", "")
                if status == psutil.STATUS_RUNNING:
                    processes_run += 1
                elif status == psutil.STATUS_DISK_SLEEP:
                    processes_disk += 1
                all_procs.append(
                    {
                        "pid": info["pid"],
                        "name": info.get("name", "unknown"),
                        "cpu_pct": norm_cpu,
                        "ram_bytes": ram_bytes,
                        "threads": info.get("num_threads", 0),
                        "status": status,
                    }
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        top_procs = sorted(all_procs, key=lambda p: p["cpu_pct"], reverse=True)[
            : settings.max_top_processes
        ]
    except Exception as exc:
        logger.debug("Process collection error: %s", exc)

    # Load average (rolling 60-sample mean)
    _state.cpu_history.append(cpu_total_pct)
    load_avg = rolling_avg(list(_state.cpu_history), _LOAD_WINDOW)

    # Scale mode breakdown proportionally to normalized total
    total_mode = cpu_user + cpu_system + cpu_softirq
    if total_mode > 0:
        scale = cpu_total_pct / total_mode
        cpu_user = min(cpu_user * scale, 100.0)
        cpu_system = min(cpu_system * scale, 100.0)
        cpu_softirq = min(cpu_softirq * scale, 100.0)

    _state.prev_ts = now

    return {
        "ts": ts,
        "cpu_user_pct": round(cpu_user, 2),
        "cpu_system_pct": round(cpu_system, 2),
        "cpu_iowait_pct": round(min(io_wait, 100.0), 2),
        "cpu_softirq_pct": round(cpu_softirq, 2),
        "cpu_total_pct": round(cpu_total_pct, 2),
        "irqs_per_sec": round(irqs_per_sec, 2),
        "ctx_switches_s": round(ctx_per_sec, 2),
        "load_avg_1m": round(load_avg, 2),
        "ram_total_bytes": ram_total,
        "ram_used_bytes": ram_used,
        "processes_run": processes_run,
        "processes_disk": processes_disk,
        "cores": [
            {"core_id": i, "usage_pct": round(p, 2)} for i, p in enumerate(per_core)
        ],
        "top_processes": top_procs,
    }


async def _handle_peak(snapshot: dict[str, Any]) -> None:
    cpu = snapshot["cpu_total_pct"]
    ts = snapshot["ts"]
    top_proc = snapshot["top_processes"][0] if snapshot["top_processes"] else None

    if cpu >= settings.cpu_peak_threshold:
        if _state.peak_start_ts is None:
            _state.peak_start_ts = ts
            _state.peak_start_cpu = cpu
        else:
            _state.peak_start_cpu = max(_state.peak_start_cpu, cpu)
    elif _state.peak_start_ts is not None:
        duration = ts - _state.peak_start_ts
        peak = {
            "ts": _state.peak_start_ts,
            "cpu_pct": _state.peak_start_cpu,
            "pid": top_proc["pid"] if top_proc else None,
            "proc_name": top_proc["name"] if top_proc else None,
            "duration_s": float(duration),
        }
        try:
            async with get_db() as db:
                await peaks_repo.insert_peak(db, peak)
        except Exception as exc:
            logger.debug("Peak insert failed: %s", exc)
        _state.peak_start_ts = None
        _state.peak_start_cpu = 0.0


async def _persist_snapshot(snapshot: dict[str, Any]) -> None:
    db_row = {k: v for k, v in snapshot.items() if k not in ("cores", "top_processes")}
    try:
        async with get_db() as db:
            await snap_repo.insert_snapshot(db, db_row)
            if snapshot["top_processes"]:
                await proc_repo.insert_process_batch(
                    db, snapshot["ts"], snapshot["top_processes"]
                )
            if snapshot["cores"]:
                await db.executemany(
                    "INSERT INTO cpu_cores (ts, core_id, usage_pct) VALUES (?,?,?)",
                    [
                        (snapshot["ts"], c["core_id"], c["usage_pct"])
                        for c in snapshot["cores"]
                    ],
                )
                await db.commit()
    except Exception as exc:
        logger.warning("DB persist error: %s", exc)


async def _evaluate_alerts(snapshot: dict[str, Any]) -> None:
    try:
        from jotelulu_javier.alerting.evaluator import evaluate_snapshot

        await evaluate_snapshot(snapshot)
    except Exception as exc:
        logger.debug("Alert evaluation error: %s", exc)


async def _collect_events_async() -> None:
    if not event_log.is_available():
        return
    try:
        events = await asyncio.to_thread(event_log.read_recent_events, 20, 60)
        if events:
            async with get_db() as db:
                await ev_repo.insert_event_batch(db, events)
    except Exception as exc:
        logger.debug("Event log collection error: %s", exc)


async def run_collector() -> None:
    """Main collection loop — runs indefinitely until cancelled."""
    logger.info(
        "Collector started (interval=%.1fs, cpu_count=%d)",
        settings.collector_interval_s,
        _CPU_COUNT,
    )
    # Prime psutil CPU counters (first call always returns 0.0)
    psutil.cpu_percent(percpu=True, interval=None)
    psutil.cpu_times_percent(interval=None)

    event_tick = 0

    while True:
        try:
            snapshot = await asyncio.to_thread(_collect_once_sync)
            await _handle_peak(snapshot)
            await _persist_snapshot(snapshot)

            try:
                broadcast_queue.put_nowait(snapshot)
            except asyncio.QueueFull:
                try:
                    broadcast_queue.get_nowait()
                    broadcast_queue.put_nowait(snapshot)
                except Exception:
                    pass

            # Alert evaluation (non-blocking background task)
            asyncio.create_task(_evaluate_alerts(snapshot))

            event_tick += 1
            if event_tick >= 30:
                event_tick = 0
                asyncio.create_task(_collect_events_async())

        except asyncio.CancelledError:
            logger.info("Collector stopped")
            return
        except Exception as exc:
            logger.error("Collector error: %s", exc, exc_info=True)

        await asyncio.sleep(settings.collector_interval_s)
