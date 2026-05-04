import pytest

from jotelulu_javier.core.analyzer import (
    build_recommended_solutions,
    build_synthesis_report,
    detect_top_causes,
)


def _make_snapshots(
    n: int = 5,
    cpu_total: float = 10.0,
    cpu_system: float = 5.0,
    irqs: float = 1000.0,
    ctx: float = 10000.0,
    iowait: float = 5.0,
    ram_used: int = 4_000_000_000,
    ram_total: int = 16_000_000_000,
) -> list[dict]:
    return [
        {
            "cpu_total_pct": cpu_total,
            "cpu_system_pct": cpu_system,
            "irqs_per_sec": irqs,
            "ctx_switches_s": ctx,
            "cpu_iowait_pct": iowait,
            "ram_used_bytes": ram_used,
            "ram_total_bytes": ram_total,
        }
    ] * n


class TestDetectTopCauses:
    def test_empty_snapshots_returns_empty(self):
        assert detect_top_causes([]) == []

    def test_healthy_system_no_causes(self):
        snaps = _make_snapshots(
            cpu_total=10.0, cpu_system=5.0, irqs=500.0, ctx=5000.0, iowait=3.0
        )
        causes = detect_top_causes(snaps, ram_total=16_000_000_000)
        assert causes == []

    def test_high_cpu_detected(self):
        snaps = _make_snapshots(cpu_total=85.0)
        causes = detect_top_causes(snaps)
        categories = [c.category for c in causes]
        assert "High CPU Utilization" in categories

    def test_high_cpu_critical_severity(self):
        snaps = _make_snapshots(cpu_total=95.0)
        causes = detect_top_causes(snaps)
        high_cpu = next(c for c in causes if c.category == "High CPU Utilization")
        assert high_cpu.severity == "critical"

    def test_high_system_cpu_detected(self):
        snaps = _make_snapshots(cpu_system=35.0)
        causes = detect_top_causes(snaps)
        categories = [c.category for c in causes]
        assert "High Kernel/System CPU" in categories

    def test_high_irq_detected(self):
        snaps = _make_snapshots(irqs=8000.0)
        causes = detect_top_causes(snaps)
        categories = [c.category for c in causes]
        assert "Elevated Interrupt Rate" in categories

    def test_high_ctx_detected(self):
        snaps = _make_snapshots(ctx=60000.0)
        causes = detect_top_causes(snaps)
        categories = [c.category for c in causes]
        assert "High Context Switch Rate" in categories

    def test_high_iowait_detected(self):
        snaps = _make_snapshots(iowait=25.0)
        causes = detect_top_causes(snaps)
        categories = [c.category for c in causes]
        assert "I/O Wait Pressure" in categories

    def test_memory_pressure_detected(self):
        snaps = _make_snapshots(ram_used=15_500_000_000, ram_total=16_000_000_000)
        causes = detect_top_causes(snaps, ram_total=16_000_000_000)
        categories = [c.category for c in causes]
        assert "Memory Pressure" in categories

    def test_causes_sorted_by_value_desc(self):
        snaps = _make_snapshots(cpu_total=85.0, irqs=8000.0)
        causes = detect_top_causes(snaps)
        values = [c.value for c in causes]
        assert values == sorted(values, reverse=True)


class TestBuildRecommendedSolutions:
    def test_no_causes_returns_healthy_message(self):
        solutions = build_recommended_solutions([])
        assert len(solutions) == 1
        assert (
            "normal" in solutions[0].title.lower()
            or "normally" in solutions[0].description.lower()
        )

    def test_solution_per_cause_category(self):
        from jotelulu_javier.api.schemas import CauseItem

        causes = [
            CauseItem(
                category="High CPU Utilization",
                description="",
                severity="high",
                value=85.0,
            ),
            CauseItem(
                category="Elevated Interrupt Rate",
                description="",
                severity="medium",
                value=6000.0,
            ),
        ]
        solutions = build_recommended_solutions(causes)
        assert len(solutions) == 2
        assert solutions[0].priority < solutions[1].priority


class TestBuildSynthesisReport:
    def test_empty_snapshots_returns_warmup_message(self):
        report = build_synthesis_report([], [], [])
        assert (
            "warming up" in report.summary.lower()
            or "no data" in report.summary.lower()
        )
        assert report.avg_cpu_total == 0.0

    def test_healthy_summary_content(self):
        snaps = _make_snapshots(cpu_total=15.0)
        report = build_synthesis_report(snaps, [], [])
        assert "15.0" in report.summary or "healthy" in report.summary.lower()

    def test_high_load_summary_lists_causes(self):
        snaps = _make_snapshots(cpu_total=80.0, irqs=8000.0)
        report = build_synthesis_report(snaps, [], [])
        assert len(report.causes) > 0
        assert "80.0" in report.summary or "load" in report.summary.lower()

    def test_avg_values_computed(self):
        snaps = _make_snapshots(cpu_total=20.0, irqs=3000.0, ctx=15000.0, iowait=8.0)
        report = build_synthesis_report(snaps, [], [])
        assert report.avg_cpu_total == pytest.approx(20.0)
        assert report.avg_irqs_per_sec == pytest.approx(3000.0)

    def test_top_process_populated(self):
        snaps = _make_snapshots()
        procs = [{"name": "chrome.exe", "avg_cpu_pct": 15.0, "pid": 123}]
        report = build_synthesis_report(snaps, procs, [])
        assert report.top_process_name == "chrome.exe"
