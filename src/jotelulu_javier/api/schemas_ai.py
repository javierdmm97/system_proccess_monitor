"""Pydantic schemas for Phase 2: AI chat, alerting, export, MCP."""

from typing import Any

from pydantic import BaseModel, Field


# ── Chat ──────────────────────────────────────────────────────────────────────


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4096)
    conversation_id: int | None = None


class ChatMessageSchema(BaseModel):
    id: int | None = None
    conversation_id: int
    ts: int
    role: str
    content: str


class ConversationSchema(BaseModel):
    id: int
    created_at: int
    title: str
    provider: str
    message_count: int = 0


class ChatResponse(BaseModel):
    conversation_id: int
    message_id: int
    content: str
    provider: str
    rag_sources: list[str] = Field(default_factory=list)


class ChatStatusResponse(BaseModel):
    available: bool
    provider: str
    rag_enabled: bool


# ── Alerting ──────────────────────────────────────────────────────────────────


class AlertRuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    metric: str = Field(..., pattern=r"^[a-z_]+$")
    threshold: float
    operator: str = Field(default="gt", pattern=r"^(gt|lt|gte|lte)$")
    webhook_url: str = ""
    cooldown_s: int = Field(default=300, ge=0)
    enabled: bool = True


class AlertRuleUpdate(BaseModel):
    name: str | None = None
    threshold: float | None = None
    operator: str | None = Field(default=None, pattern=r"^(gt|lt|gte|lte)$")
    webhook_url: str | None = None
    cooldown_s: int | None = Field(default=None, ge=0)
    enabled: bool | None = None


class AlertRuleSchema(BaseModel):
    id: int
    name: str
    metric: str
    threshold: float
    operator: str
    webhook_url: str
    cooldown_s: int
    enabled: bool


class AlertSchema(BaseModel):
    id: int
    rule_id: int
    ts: int
    metric_value: float
    message: str
    notified: bool


# ── Export ────────────────────────────────────────────────────────────────────


class ExportFormat(str):
    CSV = "csv"
    JSON = "json"


# ── MCP ───────────────────────────────────────────────────────────────────────


class McpToolDescriptor(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class McpInfo(BaseModel):
    enabled: bool
    sse_endpoint: str
    tools: list[McpToolDescriptor]
