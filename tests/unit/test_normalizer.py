import pytest

from jotelulu_javier.core.normalizer import (
    approx_iowait_pct,
    delta_per_second,
    normalize_cpu_percent,
    rolling_avg,
)


class TestNormalizeCpuPercent:
    def test_zero_raw(self):
        assert normalize_cpu_percent(0.0, 4) == 0.0

    def test_normal_value(self):
        assert normalize_cpu_percent(200.0, 4) == pytest.approx(50.0)

    def test_single_core(self):
        assert normalize_cpu_percent(75.0, 1) == pytest.approx(75.0)

    def test_caps_at_100(self):
        assert normalize_cpu_percent(500.0, 4) == 100.0

    def test_already_at_100(self):
        assert normalize_cpu_percent(400.0, 4) == 100.0

    def test_sixteen_cores(self):
        assert normalize_cpu_percent(800.0, 16) == pytest.approx(50.0)

    def test_negative_clamped_to_zero(self):
        assert normalize_cpu_percent(-10.0, 4) == 0.0

    def test_cpu_count_one_caps(self):
        assert normalize_cpu_percent(150.0, 1) == 100.0


class TestRollingAvg:
    def test_empty_returns_zero(self):
        assert rolling_avg([], 60) == 0.0

    def test_single_value(self):
        assert rolling_avg([42.0], 60) == pytest.approx(42.0)

    def test_uses_last_n_samples(self):
        values = [100.0] * 10 + [0.0] * 10
        assert rolling_avg(values, window=10) == pytest.approx(0.0)

    def test_window_larger_than_list(self):
        values = [10.0, 20.0, 30.0]
        assert rolling_avg(values, window=60) == pytest.approx(20.0)

    def test_exact_window(self):
        values = [2.0, 4.0, 6.0]
        assert rolling_avg(values, window=3) == pytest.approx(4.0)


class TestDeltaPerSecond:
    def test_normal_delta(self):
        assert delta_per_second(1100, 1000, 0.5) == pytest.approx(200.0)

    def test_zero_elapsed_returns_zero(self):
        assert delta_per_second(1100, 1000, 0.0) == 0.0

    def test_no_change(self):
        assert delta_per_second(1000, 1000, 1.0) == 0.0

    def test_counter_wrap_clamped(self):
        # Simulated counter reset: current < previous → clamp to 0
        assert delta_per_second(100, 5000, 1.0) == 0.0

    def test_one_second_interval(self):
        assert delta_per_second(2000, 1000, 1.0) == pytest.approx(1000.0)


class TestApproxIowaitPct:
    def test_zero_io_returns_zero(self):
        assert approx_iowait_pct(0, 0, 1.0) == 0.0

    def test_below_saturation(self):
        result = approx_iowait_pct(50_000_000, 50_000_000, 1.0)
        assert 0.0 < result < 100.0

    def test_high_io_capped_at_100(self):
        result = approx_iowait_pct(10**12, 10**12, 1.0)
        assert result == 100.0

    def test_zero_elapsed_returns_zero(self):
        assert approx_iowait_pct(1_000_000, 1_000_000, 0.0) == 0.0
