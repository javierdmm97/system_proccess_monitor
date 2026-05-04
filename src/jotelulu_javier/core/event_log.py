"""Windows Event Log reader. Gracefully degrades when pywin32 is unavailable."""

import logging
import time
from typing import Any

logger = logging.getLogger(__name__)

try:
    import win32evtlog
    import win32evtlogutil

    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False
    logger.warning("pywin32 not available — Windows Event Log collection disabled")

_LEVEL_MAP = {
    1: "Critical",
    2: "Error",
    3: "Warning",
    4: "Information",
    5: "Verbose",
}

_LOG_SOURCES = ["System", "Application"]


def is_available() -> bool:
    return _AVAILABLE


def read_recent_events(
    max_entries: int = 50, lookback_seconds: int = 300
) -> list[dict[str, Any]]:
    if not _AVAILABLE:
        return []

    results: list[dict[str, Any]] = []
    cutoff = int(time.time()) - lookback_seconds

    for source in _LOG_SOURCES:
        try:
            handle = win32evtlog.OpenEventLog(None, source)
            flags = (
                win32evtlog.EVENTLOG_BACKWARDS_READ
                | win32evtlog.EVENTLOG_SEQUENTIAL_READ
            )
            while True:
                events = win32evtlog.ReadEventLog(handle, flags, 0)
                if not events:
                    break
                for ev in events:
                    ev_ts = int(ev.TimeGenerated.timestamp())
                    if ev_ts < cutoff:
                        break
                    try:
                        message = win32evtlogutil.SafeFormatMessage(ev, source)
                    except Exception:
                        message = str(ev.StringInserts) if ev.StringInserts else ""
                    results.append(
                        {
                            "ts": ev_ts,
                            "source": source,
                            "event_id": ev.EventID & 0xFFFF,
                            "level": _LEVEL_MAP.get(ev.EventType, "Information"),
                            "message": (message or "")[:500],
                        }
                    )
                    if len(results) >= max_entries:
                        break
                if len(results) >= max_entries:
                    break
            win32evtlog.CloseEventLog(handle)
        except Exception as exc:
            logger.debug("Could not read event log '%s': %s", source, exc)

    return results[:max_entries]
