import pytest
from pydantic import ValidationError


def test_defaults_without_env(monkeypatch):
    monkeypatch.delenv("APP_HOST", raising=False)
    monkeypatch.delenv("APP_PORT", raising=False)
    monkeypatch.delenv("DB_PATH", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)

    from jotelulu_javier.config import Settings

    s = Settings(_env_file=None)
    assert s.app_host == "127.0.0.1"
    assert s.app_port == 8000
    assert s.log_level == "INFO"
    assert s.collector_interval_s == 1.0
    assert s.cpu_peak_threshold == 3.0
    assert s.max_top_processes == 10


def test_env_var_override(monkeypatch):
    monkeypatch.setenv("APP_PORT", "9090")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    from jotelulu_javier.config import Settings

    s = Settings(_env_file=None)
    assert s.app_port == 9090
    assert s.log_level == "DEBUG"


def test_invalid_port_raises(monkeypatch):
    monkeypatch.setenv("APP_PORT", "99999")

    from jotelulu_javier.config import Settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_interval_raises(monkeypatch):
    monkeypatch.setenv("COLLECTOR_INTERVAL_S", "0")

    from jotelulu_javier.config import Settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_db_path_has_data_dir():
    from jotelulu_javier.config import Settings

    s = Settings(_env_file=None)
    assert "data" in s.db_path
    assert s.db_path.endswith("monitor.db")
