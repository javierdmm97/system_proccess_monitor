from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    log_level: str = "INFO"

    # Database
    db_path: str = str(_BASE_DIR / "data" / "monitor.db")

    # Collector
    collector_interval_s: float = 1.0
    cpu_peak_threshold: float = 3.0
    max_top_processes: int = 10
    max_interrupt_sources: int = 5

    # CORS — comma-separated list of allowed origins
    cors_allow_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    # Data retention (days; 0 = keep forever)
    retention_days: int = 30

    # AI provider: "claude", "openai", "azure_openai", or "" (disabled)
    ai_provider: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = "gpt-4o"

    # RAG / knowledge base
    rag_enabled: bool = False
    rag_chroma_path: str = str(_BASE_DIR / "data" / "chroma")

    # Chat
    chat_max_history: int = 20

    # MCP server
    mcp_enabled: bool = True

    # Alerting defaults (per-rule overrides stored in DB)
    alert_cpu_threshold: float = 90.0
    alert_ram_threshold: float = 90.0
    alert_webhook_url: str = ""
    alert_cooldown_s: int = 300

    @field_validator("app_port")
    @classmethod
    def validate_port(_cls, v: int) -> int:
        if not (1 <= v <= 65535):
            raise ValueError(f"port must be 1–65535, got {v}")
        return v

    @field_validator("collector_interval_s")
    @classmethod
    def validate_interval(_cls, v: float) -> float:
        if v <= 0:
            raise ValueError("collector_interval_s must be positive")
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


settings = Settings()
