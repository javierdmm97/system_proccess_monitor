from enum import Enum

from pydantic import BaseModel, Field


class IntervalEnum(str, Enum):
    m1 = "1m"
    m5 = "5m"
    m15 = "15m"
    m30 = "30m"
    h1 = "1h"
    h6 = "6h"
    h24 = "24h"
    d7 = "7d"
    d30 = "30d"

    def to_seconds(self) -> int:
        _MAP = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "30m": 1800,
            "1h": 3600,
            "6h": 21600,
            "24h": 86400,
            "7d": 604800,
            "30d": 2592000,
        }
        return _MAP[self.value]


class CoreUsage(BaseModel):
    core_id: int
    usage_pct: float


class ProcessInfo(BaseModel):
    pid: int | None = None
    name: str
    cpu_pct: float
    ram_bytes: int
    threads: int = 0
    status: str = ""


class SnapshotSchema(BaseModel):
    ts: int
    cpu_user_pct: float
    cpu_system_pct: float
    cpu_iowait_pct: float
    cpu_softirq_pct: float
    cpu_total_pct: float
    irqs_per_sec: float
    ctx_switches_s: float
    load_avg_1m: float
    ram_total_bytes: int
    ram_used_bytes: int
    processes_run: int
    processes_disk: int
    cores: list[CoreUsage] = Field(default_factory=list)
    top_processes: list[ProcessInfo] = Field(default_factory=list)


class HistoryPoint(BaseModel):
    ts: int
    cpu_user_pct: float
    cpu_system_pct: float
    cpu_iowait_pct: float
    cpu_softirq_pct: float
    cpu_total_pct: float
    irqs_per_sec: float
    ctx_switches_s: float
    load_avg_1m: float
    ram_used_bytes: int


class HistoryResponse(BaseModel):
    interval: str
    points: list[HistoryPoint]


class PeakSchema(BaseModel):
    id: int | None = None
    ts: int
    cpu_pct: float
    pid: int | None = None
    proc_name: str | None = None
    duration_s: float = 0.0


class PeaksResponse(BaseModel):
    threshold: float
    total_count: int
    peaks: list[PeakSchema]


class CauseItem(BaseModel):
    category: str
    description: str
    severity: str  # low / medium / high / critical
    value: float = 0.0


class SolutionItem(BaseModel):
    title: str
    description: str
    priority: int  # 1 = highest


class SynthesisReport(BaseModel):
    summary: str
    avg_cpu_total: float
    avg_irqs_per_sec: float
    avg_ctx_switches_s: float
    avg_iowait: float
    top_process_name: str | None = None
    top_process_cpu: float = 0.0
    causes: list[CauseItem]
    solutions: list[SolutionItem]


class InterruptSource(BaseModel):
    source_name: str
    total_count: int


class EventSchema(BaseModel):
    id: int | None = None
    ts: int
    source: str
    event_id: int
    level: str
    message: str


class SampleCountResponse(BaseModel):
    total_samples: int


class HealthResponse(BaseModel):
    status: str
    db: str
    collector: str
