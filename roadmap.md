# Roadmap

## Phase 1 — Core Monitoring (current)

- [x] Real-time OS metrics collection (psutil, 1s interval)
- [x] SQLite storage with WAL mode (GB-scale, persistent across restarts)
- [x] FastAPI web server with WebSocket live feed
- [x] Time intervals: 1m, 5m, 15m, 30m, 1h, 6h, 24h, 7d, 30d
- [x] CPU Heatmap by core
- [x] Global CPU breakdown (User / System / IOWait / SoftIRQ)
- [x] Top 10 processes widget
- [x] Top 5 interrupt sources widget
- [x] IRQs/s and Context Switches/s tracking
- [x] Rule-based bottleneck analysis (cause detection + solutions)
- [x] Critical CPU Peaks tracker (top 10, configurable threshold)
- [x] Windows Event Log correlation (optional pywin32)
- [x] PDF export (client-side jsPDF)
- [x] Sample count display
- [x] Auto-refresh checkbox
- [x] .gitignore, .env.example
- [x] Unit + integration tests (≥20% coverage)
- [x] README with Mermaid architecture diagram

## Phase 2 — AI & Advanced Features (complete)

- [x] **AI Chatbox**: Integrate Claude/OpenAI and Azure OpenAI API for natural-language analysis
  - APIKey via `.env`; app works without it (graceful degradation)
  - Chat endpoint backed by conversation history
- [x] **MCP Server**: Expose key metrics as an MCP endpoint
  - Tool: `get_system_summary` returning current snapshot + top causes
  - Tool: `query_history` for time-range queries
- [x] **RAG Integration**: Open-source vector DB (Chroma)
  - Pre-load KB with system troubleshooting guides
  - LLM queries RAG before generating recommendations
  - Keyword fallback for environments without Chroma wheels (e.g. Python 3.14)
- [x] **Docker**: Multi-stage Dockerfile + docker-compose.yml
- [x] **Alerting**: Configurable thresholds with notification hooks
- [x] **Data Retention**: Configurable history pruning / archiving
- [x] **Export formats**: CSV, JSON in addition to PDF

## Phase 3 — Production Hardening

- [x] Pass mypy, flake8, ruff, and vulture code-quality checks (zero warnings)
- [ ] Automated test coverage ≥80%
- [ ] Authentication (optional, for network-accessible deployments)
- [ ] Multi-host monitoring
- [ ] Grafana-compatible metrics export (Prometheus endpoint)
