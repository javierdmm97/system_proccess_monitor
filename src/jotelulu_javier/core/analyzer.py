"""Rule-based analysis: cause detection, synthesis reports, solution recommendations."""

from typing import Any

from jotelulu_javier.api.schemas import CauseItem, SolutionItem, SynthesisReport

_HIGH_CPU_THRESHOLD = 70.0
_HIGH_SYSTEM_THRESHOLD = 30.0
_HIGH_IRQ_THRESHOLD = 5000.0
_HIGH_CTX_THRESHOLD = 50000.0
_HIGH_IOWAIT_THRESHOLD = 20.0
_LOW_MEM_THRESHOLD = 0.15  # 15% free RAM → high memory pressure


def detect_top_causes(
    snapshots: list[dict[str, Any]],
    ram_total: int = 0,
) -> list[CauseItem]:
    if not snapshots:
        return []

    n = len(snapshots)
    avg_cpu = sum(s["cpu_total_pct"] for s in snapshots) / n
    avg_system = sum(s["cpu_system_pct"] for s in snapshots) / n
    avg_irq = sum(s["irqs_per_sec"] for s in snapshots) / n
    avg_ctx = sum(s["ctx_switches_s"] for s in snapshots) / n
    avg_iowait = sum(s["cpu_iowait_pct"] for s in snapshots) / n
    avg_ram_used = sum(s["ram_used_bytes"] for s in snapshots) / n
    effective_total = ram_total or (max(s["ram_total_bytes"] for s in snapshots) or 1)
    ram_free_ratio = 1.0 - (avg_ram_used / effective_total)

    causes: list[CauseItem] = []

    if avg_cpu >= _HIGH_CPU_THRESHOLD:
        causes.append(
            CauseItem(
                category="High CPU Utilization",
                description=(
                    f"Average CPU usage is {avg_cpu:.1f}%,"
                    " indicating sustained high load."
                ),
                severity="critical" if avg_cpu >= 90 else "high",
                value=avg_cpu,
            )
        )

    if avg_system >= _HIGH_SYSTEM_THRESHOLD:
        causes.append(
            CauseItem(
                category="High Kernel/System CPU",
                description=(
                    f"System-mode CPU is {avg_system:.1f}% — likely caused by"
                    " kernel drivers, file system operations, or device I/O."
                ),
                severity="high",
                value=avg_system,
            )
        )

    if avg_irq >= _HIGH_IRQ_THRESHOLD:
        causes.append(
            CauseItem(
                category="Elevated Interrupt Rate",
                description=(
                    f"Interrupt rate is {avg_irq:.0f}/s. High IRQ rates indicate"
                    " hardware drivers (network, storage, HID) generating"
                    " excessive interrupts."
                ),
                severity="high" if avg_irq >= 10000 else "medium",
                value=avg_irq,
            )
        )

    if avg_ctx >= _HIGH_CTX_THRESHOLD:
        causes.append(
            CauseItem(
                category="High Context Switch Rate",
                description=(
                    f"Context switches at {avg_ctx:.0f}/s suggest many threads"
                    " competing for CPU, excessive locking, or high concurrency."
                ),
                severity="medium",
                value=avg_ctx,
            )
        )

    if avg_iowait >= _HIGH_IOWAIT_THRESHOLD:
        causes.append(
            CauseItem(
                category="I/O Wait Pressure",
                description=(
                    f"I/O wait is estimated at {avg_iowait:.1f}%. Storage"
                    " subsystem may be a bottleneck (slow disk, fragmentation,"
                    " or high write amplification)."
                ),
                severity="medium" if avg_iowait < 50 else "high",
                value=avg_iowait,
            )
        )

    if ram_free_ratio < _LOW_MEM_THRESHOLD:
        causes.append(
            CauseItem(
                category="Memory Pressure",
                description=(
                    f"Only {ram_free_ratio * 100:.1f}% of RAM is free. The"
                    " system may be paging, increasing disk I/O and CPU overhead."
                ),
                severity="high",
                value=(1 - ram_free_ratio) * 100,
            )
        )

    return sorted(causes, key=lambda c: c.value, reverse=True)


def build_recommended_solutions(causes: list[CauseItem]) -> list[SolutionItem]:
    solutions: list[SolutionItem] = []
    categories = {c.category for c in causes}
    priority = 1

    if "High CPU Utilization" in categories:
        solutions.append(
            SolutionItem(
                title="Profile and optimize CPU-intensive code",
                description=(
                    "Use a profiler (e.g., py-spy, VTune) to identify hot"
                    " functions. Consider parallelization, algorithm"
                    " optimization, or offloading to background threads."
                ),
                priority=priority,
            )
        )
        priority += 1

    if "High Kernel/System CPU" in categories:
        solutions.append(
            SolutionItem(
                title="Investigate kernel-mode drivers",
                description=(
                    "Check Device Manager for driver warnings. Update or roll"
                    " back recently changed drivers. Use Windows Performance"
                    " Analyzer (WPA) to trace kernel activity."
                ),
                priority=priority,
            )
        )
        priority += 1

    if "Elevated Interrupt Rate" in categories:
        solutions.append(
            SolutionItem(
                title="Reduce hardware interrupt sources",
                description=(
                    "Disable interrupt moderation if supported by your NIC."
                    " Check for malfunctioning devices. Consider assigning IRQ"
                    " affinity to isolate high-IRQ devices to specific cores."
                ),
                priority=priority,
            )
        )
        priority += 1

    if "High Context Switch Rate" in categories:
        solutions.append(
            SolutionItem(
                title="Reduce thread contention",
                description=(
                    "Profile lock contention. Reduce the number of active"
                    " threads, use lock-free data structures, or batch small"
                    " work units to reduce scheduling overhead."
                ),
                priority=priority,
            )
        )
        priority += 1

    if "I/O Wait Pressure" in categories:
        solutions.append(
            SolutionItem(
                title="Optimize disk I/O",
                description=(
                    "Consider an SSD upgrade if using HDD. Check for fragmentation. "
                    "Add write caching or use async I/O patterns. "
                    "Monitor with Resource Monitor."
                ),
                priority=priority,
            )
        )
        priority += 1

    if "Memory Pressure" in categories:
        solutions.append(
            SolutionItem(
                title="Reduce memory usage or add RAM",
                description=(
                    "Identify top memory consumers. Tune application memory pools. "
                    "Increase the page file temporarily if "
                    "RAM cannot be added immediately."
                ),
                priority=priority,
            )
        )
        priority += 1

    if not solutions:
        solutions.append(
            SolutionItem(
                title="System operating normally",
                description="No significant bottlenecks detected in "
                "the selected time interval.",
                priority=1,
            )
        )

    return solutions


def build_synthesis_report(
    snapshots: list[dict[str, Any]],
    top_processes: list[dict[str, Any]],
    peaks: list[dict[str, Any]],
) -> SynthesisReport:
    if not snapshots:
        return SynthesisReport(
            summary="No data collected yet. The monitor is still warming up.",
            avg_cpu_total=0.0,
            avg_irqs_per_sec=0.0,
            avg_ctx_switches_s=0.0,
            avg_iowait=0.0,
            causes=[],
            solutions=build_recommended_solutions([]),
        )

    n = len(snapshots)
    avg_cpu = sum(s["cpu_total_pct"] for s in snapshots) / n
    avg_irq = sum(s["irqs_per_sec"] for s in snapshots) / n
    avg_ctx = sum(s["ctx_switches_s"] for s in snapshots) / n
    avg_iowait = sum(s["cpu_iowait_pct"] for s in snapshots) / n
    ram_total = max(s["ram_total_bytes"] for s in snapshots) or 1

    causes = detect_top_causes(snapshots, ram_total)
    solutions = build_recommended_solutions(causes)

    top_proc = top_processes[0] if top_processes else None
    top_proc_name = top_proc["name"] if top_proc else None
    top_proc_cpu = (
        top_proc.get("avg_cpu_pct") or top_proc.get("cpu_pct", 0.0) if top_proc else 0.0
    )

    peak_note = ""
    if peaks:
        peak_note = (
            f" {len(peaks)} CPU peak(s) recorded (highest: {peaks[0]['cpu_pct']:.1f}%)."
        )

    if causes:
        cause_names = ", ".join(c.category for c in causes[:3])
        summary = (
            f"System is under load with average CPU at {avg_cpu:.1f}%. "
            f"Primary concerns: {cause_names}.{peak_note}"
        )
    else:
        summary = f"System is healthy. Average CPU at {avg_cpu:.1f}%.{peak_note}"

    return SynthesisReport(
        summary=summary,
        avg_cpu_total=round(avg_cpu, 2),
        avg_irqs_per_sec=round(avg_irq, 2),
        avg_ctx_switches_s=round(avg_ctx, 2),
        avg_iowait=round(avg_iowait, 2),
        top_process_name=top_proc_name,
        top_process_cpu=round(float(top_proc_cpu), 2),
        causes=causes,
        solutions=solutions,
    )
