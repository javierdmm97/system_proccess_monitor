"""Pure math functions for CPU metric normalization. No I/O, no side effects."""

_IO_SATURATION_BYTES_PER_S = 500_000_000  # 500 MB/s as 100% IO saturation baseline


def normalize_cpu_percent(raw_pct: float, cpu_count: int) -> float:
    """Convert raw psutil aggregate CPU % to a 0–100 normalized value.

    psutil reports per-process CPU % as N*100 on an N-core system.
    Dividing by cpu_count gives the fraction of total CPU capacity used.
    """
    if raw_pct <= 0:
        return 0.0
    normalized = raw_pct / cpu_count
    return min(normalized, 100.0)


def rolling_avg(values: list[float], window: int) -> float:
    """Return mean of the last `window` elements. Returns 0.0 for empty input."""
    if not values:
        return 0.0
    tail = values[-window:]
    return sum(tail) / len(tail)


def delta_per_second(current: int, previous: int, elapsed: float) -> float:
    """Compute rate-of-change per second between two monotonic counter readings.

    Returns 0.0 on counter wrap/reset (current < previous) or zero elapsed time.
    """
    if elapsed <= 0 or current < previous:
        return 0.0
    return (current - previous) / elapsed


def approx_iowait_pct(
    read_bytes_delta: int,
    write_bytes_delta: int,
    elapsed: float,
) -> float:
    """Approximate IO Wait % from disk byte throughput (Windows has no native iowait).

    Uses a saturation threshold: at _IO_SATURATION_BYTES_PER_S total throughput → 100%.
    """
    if elapsed <= 0:
        return 0.0
    total_bytes_per_s = (read_bytes_delta + write_bytes_delta) / elapsed
    ratio = total_bytes_per_s / _IO_SATURATION_BYTES_PER_S
    return min(ratio * 100.0, 100.0)
