# Changelog

All notable changes to this project will be documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)

## [0.2.1] — 2026-05-03

### Fixed
- **Azure OpenAI provider** now uses the standard `AsyncOpenAI(base_url=..., api_key=...)` pattern (Azure AI Foundry style) instead of `AsyncAzureOpenAI`, which required an `api_version` that modern deployments do not use
- `azure_openai_api_version` setting removed — no longer needed
- `mcp` moved from optional extra to core dependency (always installed with `poetry install`)
- Removed stale `[project.optional-dependencies] mcp` group from `pyproject.toml`

## [0.2.0] — 2026-05-03

### Added
- **AI Chatbox**: multi-provider support (Claude, OpenAI, Azure OpenAI); graceful degradation when no key configured; conversation history persisted in SQLite; `/chat` page
- **MCP Server**: FastMCP-based server mounted at `/mcp` (SSE transport); `get_system_summary` and `query_history` tools; graceful degradation if `mcp` package absent
- **RAG Integration**: Chroma vector DB with keyword fallback for Python 3.14; 15 pre-seeded KB articles about Windows performance troubleshooting; RAG results injected into AI chat context
- **Docker**: multi-stage `Dockerfile` (builder + slim runtime) + `docker-compose.yml` with named volume for persistence; `.dockerignore`
- **Alerting**: configurable alert rules (metric, threshold, operator, cooldown, webhook URL); per-rule enable/disable; triggered alerts stored in DB; non-blocking webhook POST via httpx; `/alerts` page
- **Data Retention**: background task prunes DB rows older than `RETENTION_DAYS` (0 = keep forever); runs hourly
- **Export formats**: `GET /api/export/csv` and `GET /api/export/json` streaming endpoints for any interval
- **Navigation**: top nav bar linking Dashboard / AI Chat / Alerts on all pages
- Phase 2 DB tables: `chat_conversations`, `chat_messages`, `alert_rules`, `alerts`
- New settings: `AI_PROVIDER`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `AZURE_OPENAI_*`, `RAG_ENABLED`, `RAG_CHROMA_PATH`, `MCP_ENABLED`, `ALERT_*`, `RETENTION_DAYS`, `CORS_ALLOW_ORIGINS`, `CHAT_MAX_HISTORY`
- `httpx` added to core runtime dependencies (used by alert webhooks)

## [0.1.0] — 2026-05-03

### Added
- Initial release — Phase 1 complete
- Real-time OS metric collection via `psutil` (CPU, RAM, processes, IRQs, context switches)
- SQLite database with WAL mode for high-throughput persistent storage
- FastAPI web server with WebSocket endpoint (`/ws/live`) for real-time push
- REST API: metrics history, top processes, interrupt sources, analysis, events, sample count
- CPU normalization: all metrics relative to total system capacity (max 100%)
- Windows load average approximation via 60-sample rolling mean
- IO Wait approximation from disk throughput delta
- CPU Heatmap by core (canvas-based, color-coded green→yellow→red)
- Global CPU line chart (User / System / IOWait / SoftIRQ)
- Per-core bar chart and IRQs/Ctx Switches bar chart
- Top 10 processes live list with CPU bars
- Top 5 interrupt sources
- Rule-based bottleneck analyzer: High CPU, High Kernel CPU, High IRQ, High Ctx Switches, IO Wait, Memory Pressure
- Critical CPU Peaks tracker with top-10 list
- Synthesis report with cause descriptions and recommended solutions
- Windows Event Log correlation section (optional, requires pywin32)
- Client-side PDF export via jsPDF + autotable
- Auto-refresh checkbox and time interval selector
- Data sample count display
- Graceful degradation without `.env` or `pywin32`
- Unit tests: `normalizer`, `analyzer`, `config` (TDD)
- Integration tests: all DB repositories + API endpoints
- `.gitignore`, `.env.example`, README with Mermaid diagram
- `roadmap.md` for Phase 2 planning
