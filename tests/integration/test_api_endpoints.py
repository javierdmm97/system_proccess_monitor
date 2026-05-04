"""Integration tests for API endpoints using FastAPI TestClient with temp SQLite DB."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from jotelulu_javier.config import settings as app_settings


@pytest.fixture
def client(tmp_path, monkeypatch):
    """TestClient with isolated temp DB. Collector is mocked so nothing polls psutil."""
    db_file = str(tmp_path / "test.db")

    # Mutate the singleton settings so connection.py picks up the test DB path
    original_db_path = app_settings.db_path
    app_settings.db_path = db_file
    try:
        with (
            patch(
                "jotelulu_javier.core.collector.run_collector",
                new_callable=AsyncMock,
            ),
            patch(
                "jotelulu_javier.api.lifespan._broadcaster",
                new_callable=AsyncMock,
            ),
        ):
            from jotelulu_javier.api.app_factory import create_app
            app = create_app()
            with TestClient(app, raise_server_exceptions=True) as c:
                yield c
    finally:
        app_settings.db_path = original_db_path


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"


class TestMetricsEndpoints:
    def test_current_metrics_empty_returns_null(self, client):
        resp = client.get("/api/metrics/current")
        assert resp.status_code == 200
        assert resp.json() is None

    def test_history_empty_returns_empty_list(self, client):
        resp = client.get("/api/metrics/history?interval=1m")
        assert resp.status_code == 200
        data = resp.json()
        assert data["points"] == []
        assert data["interval"] == "1m"

    def test_history_all_intervals_valid(self, client):
        for interval in ["1m", "5m", "15m", "30m", "1h", "6h", "24h", "7d", "30d"]:
            resp = client.get(f"/api/metrics/history?interval={interval}")
            assert resp.status_code == 200, f"Failed for interval={interval}"

    def test_history_invalid_interval_returns_422(self, client):
        resp = client.get("/api/metrics/history?interval=99z")
        assert resp.status_code == 422

    def test_sample_count_empty(self, client):
        resp = client.get("/api/stats/sample_count")
        assert resp.status_code == 200
        assert resp.json()["total_samples"] == 0


class TestProcessEndpoints:
    def test_top_processes_empty(self, client):
        resp = client.get("/api/processes/top?interval=1m")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_interrupts_empty(self, client):
        resp = client.get("/api/processes/interrupts?interval=1m")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_top_processes_limit_validation(self, client):
        resp = client.get("/api/processes/top?interval=1m&limit=51")
        assert resp.status_code == 422


class TestAnalysisEndpoints:
    def test_peaks_empty(self, client):
        resp = client.get("/api/analysis/peaks")
        assert resp.status_code == 200
        data = resp.json()
        assert data["peaks"] == []
        assert data["total_count"] == 0

    def test_report_empty_db_returns_warmup_message(self, client):
        resp = client.get("/api/analysis/report?interval=1m")
        assert resp.status_code == 200
        data = resp.json()
        assert "summary" in data
        assert isinstance(data["summary"], str)
        assert len(data["summary"]) > 0

    def test_causes_empty_db(self, client):
        resp = client.get("/api/analysis/causes?interval=1m")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_solutions_empty_db_returns_fallback(self, client):
        resp = client.get("/api/analysis/solutions?interval=1m")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 1  # "system normal" fallback

    def test_peaks_threshold_param(self, client):
        resp = client.get("/api/analysis/peaks?threshold=10.0&limit=5")
        assert resp.status_code == 200
        assert resp.json()["threshold"] == 10.0


class TestEventsEndpoint:
    def test_events_empty(self, client):
        resp = client.get("/api/events?interval=5m")
        assert resp.status_code == 200
        assert resp.json() == []


class TestRootEndpoint:
    def test_root_returns_html(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers.get("content-type", "")
        assert "System Process Monitor" in resp.text
