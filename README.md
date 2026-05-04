# System Process Monitor

[![CI](https://github.com/YOUR_USERNAME/jotelulu_javier/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/jotelulu_javier/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/YOUR_USERNAME/jotelulu_javier/branch/master/graph/badge.svg)](https://codecov.io/gh/YOUR_USERNAME/jotelulu_javier)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A real-time local web application that monitors Windows OS processes, stores metrics history in SQLite, and provides a live dashboard with AI-powered analysis, configurable alerting, and an MCP server for LLM tool use.

## Features

### Phase 1 — Core Monitoring
- **Real-time metrics** collected every second via WebSocket
- **Time intervals**: 1m, 5m, 15m, 30m, 1h, 6h, 24h, 7d, 30d
- **CPU Heatmap** by core (canvas, green → yellow → red)
- **Global CPU breakdown**: User / System / IOWait / SoftIRQ
- **Widgets**: per-core bars, IRQs/s, context switches/s, top 10 processes, top 5 interrupt sources
- **Rule-based analysis**: cause detection, synthesis report, recommended solutions
- **Critical CPU Peaks** tracker (top 10, configurable threshold)
- **Windows Event Log** correlation (optional — requires `pywin32`)
- **PDF export** (client-side jsPDF)
- **Data persistence**: history survives restarts; SQLite WAL mode, GB-scale

### Phase 2 — AI & Advanced Features
- **AI Chatbox**: natural-language analysis of live metrics; supports Claude, OpenAI, and Azure OpenAI; conversation history persisted in SQLite; graceful degradation when no key configured
- **RAG**: 15 pre-seeded Windows performance KB articles; Chroma vector DB when available, keyword fallback otherwise (works on Python 3.14)
- **MCP Server**: exposes `get_system_summary` and `query_history` tools via SSE at `/mcp` — connect Claude Desktop or any MCP client
- **Alerting**: configurable rules (metric, threshold, operator, cooldown, webhook URL); `/alerts` management page
- **Data Retention**: hourly background pruning (`RETENTION_DAYS`; 0 = keep forever)
- **Export**: streaming CSV and JSON downloads for any time interval
- **Docker**: multi-stage `Dockerfile` + `docker-compose.yml`

## Architecture

```mermaid
graph TD
    Browser["Browser\n(Chart.js + jsPDF)"]
    ChatUI["Chat UI\n(/chat)"]
    AlertsUI["Alerts UI\n(/alerts)"]
    WS["WebSocket /ws/live"]
    REST["REST API /api/*"]
    FA["FastAPI App"]
    COL["Collector\n(asyncio 1s)"]
    NORM["Normalizer"]
    ANA["Analyzer\n(rule-based)"]
    EV["Event Log\n(pywin32, optional)"]
    REPO["Repositories"]
    DB[("SQLite DB\nWAL mode")]
    PSUTIL["psutil"]
    AI["AI Providers\n(Claude/OpenAI/Azure)"]
    RAG["RAG\n(Chroma / keyword)"]
    MCP["MCP Server\n(/mcp SSE)"]
    ALERT["Alerting\n(evaluator + webhook)"]
    RET["Retention\n(hourly cleaner)"]

    Browser -->|WS| WS
    Browser -->|HTTP GET| REST
    ChatUI -->|POST /api/chat| FA
    AlertsUI -->|REST /api/alerts| FA
    WS --> FA
    REST --> FA
    FA --> COL
    FA --> REPO
    FA --> AI
    FA --> MCP
    COL --> NORM
    COL --> REPO
    COL --> ALERT
    AI --> RAG
    AI --> REPO
    ALERT --> REPO
    RET --> REPO
    REPO --> DB
    COL --> PSUTIL
    COL --> EV
```

## Requirements

- Python 3.11+ (developed and tested on 3.14)
- [Poetry](https://python-poetry.org/)
- Windows 10/11 (Linux works; IO Wait and load avg are approximated on Windows)

## Installation

### Option 1: Local Installation with Poetry

```bash
# Clone the repository
git clone <your-repo-url>
cd jotelulu_javier

# Core install — dashboard + MCP server included
poetry install

# Optional: AI provider SDKs (Claude, OpenAI, Azure OpenAI)
poetry install -E ai

# Optional: Chroma vector DB for RAG (may lack wheels on Python 3.14+)
poetry install -E rag

# Optional: Windows Event Log support
poetry install -E windows-extras

# Configure environment (optional - app works with defaults)
cp .env.example .env
# Edit .env — set AI_PROVIDER and the corresponding API key to enable AI chat
# See Configuration section below for all available options
```

### Option 2: Docker (Recommended - includes all features)

```bash
# Clone the repository
git clone <your-repo-url>
cd jotelulu_javier

# Start the application (includes AI and RAG features)
docker compose up --build

# Note: First run downloads Chroma embedding model (~100MB)
# Subsequent starts are much faster as the model is cached
```

Docker includes all optional dependencies (AI providers, RAG, etc.) by default.

## Running

```bash
poetry run spm
# or
poetry run python -m jotelulu_javier.main
```

| Page | URL |
|------|-----|
| Dashboard | http://127.0.0.1:8000/ |
| AI Chat | http://127.0.0.1:8000/chat |
| Alerts | http://127.0.0.1:8000/alerts |
| MCP SSE endpoint | http://127.0.0.1:8000/mcp/sse |

## Docker

```bash
docker compose up --build
```

**Note:** First run downloads the Chroma embedding model (~100MB), which may take a few minutes. Subsequent starts are much faster as the model is cached in the Docker volume.

Data is stored in a named Docker volume (`spm_data`). Pass AI credentials via `.env` or environment variables — see `docker-compose.yml` for the full list.

The Docker image includes all optional features (AI providers, RAG, etc.) by default.

## Testing the MCP Server

**MCP Inspector** (requires Node.js — opens a browser UI):
```bash
npx -y @modelcontextprotocol/inspector
# Transport: SSE   URL: http://127.0.0.1:8000/mcp/sse
# → Connect → List Tools → run get_system_summary_tool or query_history_tool
```

**Claude Desktop** — add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "spm": { "url": "http://127.0.0.1:8000/mcp/sse", "transport": "sse" }
  }
}
```

## Running Tests

```bash
poetry run pytest
# HTML coverage report
poetry run pytest --cov=src/jotelulu_javier --cov-report=html
```

After running tests with HTML coverage, open `htmlcov/index.html` in your browser to view the detailed coverage report.

### Coverage Reports

- **Live Coverage Report**: [View on GitHub Pages](https://YOUR_USERNAME.github.io/jotelulu_javier/) (auto-updated on push to main)
- **Coverage Badge**: See the codecov badge at the top of this README
- **Local Report**: Run tests with `--cov-report=html` and open `htmlcov/index.html`

The project maintains a minimum coverage threshold of 20% (configurable in `pyproject.toml`).

## Configuration

All settings have safe defaults; the app runs without a `.env` file.

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_HOST` | `127.0.0.1` | Bind address |
| `APP_PORT` | `8000` | Port |
| `DB_PATH` | `./data/monitor.db` | SQLite path |
| `LOG_LEVEL` | `INFO` | Logging level |
| `COLLECTOR_INTERVAL_S` | `1.0` | Collection interval (s) |
| `CPU_PEAK_THRESHOLD` | `3.0` | CPU % threshold to record a peak |
| `RETENTION_DAYS` | `30` | Days to keep history (0 = forever) |
| `AI_PROVIDER` | `` | `claude` / `openai` / `azure_openai` |
| `ANTHROPIC_API_KEY` | `` | Key for Claude provider |
| `OPENAI_API_KEY` | `` | Key for OpenAI provider |
| `AZURE_OPENAI_ENDPOINT` | `` | Azure AI Foundry base URL |
| `AZURE_OPENAI_API_KEY` | `` | Azure key |
| `AZURE_OPENAI_DEPLOYMENT` | `gpt-4o` | Model deployment name |
| `RAG_ENABLED` | `false` | Enable Chroma vector search |
| `MCP_ENABLED` | `true` | Mount MCP server at `/mcp` |
| `ALERT_CPU_THRESHOLD` | `90.0` | Default CPU alert % |
| `ALERT_WEBHOOK_URL` | `` | Webhook URL for alert notifications |
| `ALERT_COOLDOWN_S` | `300` | Minimum seconds between repeat alerts |

## Project Structure

```
src/jotelulu_javier/
├── config.py               # All settings (pydantic-settings)
├── main.py                 # Entry point
├── core/
│   ├── normalizer.py       # CPU math — all values normalized to 100%
│   ├── collector.py        # 1s polling loop (psutil)
│   ├── analyzer.py         # Rule-based cause detection
│   └── event_log.py        # Windows Event Log (optional)
├── db/
│   ├── connection.py       # SQLite/WAL async context manager
│   ├── migrations.py       # Idempotent schema creation (phases 1 + 2)
│   └── repositories/       # snapshots, processes, peaks, events, chat, alerts
├── ai/
│   ├── providers/          # Claude, OpenAI, Azure OpenAI, factory
│   ├── rag/                # Chroma + keyword fallback, 15 KB articles
│   ├── prompt_builder.py   # Builds LLM messages with live metrics context
│   └── chat_service.py     # Orchestrates RAG → prompt → provider → DB
├── alerting/               # Rules repository, evaluator, webhook delivery
├── export/                 # CSV and JSON streaming writers
├── mcp/                    # FastMCP tools and SSE server
├── retention/              # Hourly DB pruning background task
└── api/
    ├── app_factory.py      # FastAPI app — routers + MCP mount
    ├── lifespan.py         # Startup / shutdown (migrations, RAG, tasks)
    ├── websocket.py        # Per-client queue broadcast
    ├── schemas.py          # Pydantic models (Phase 1)
    ├── schemas_ai.py       # Pydantic models (Phase 2)
    └── routers/            # health, metrics, processes, analysis,
                            # events, chat, alerts, export
```

## CI/CD Pipeline

This project uses GitHub Actions for continuous integration and automated releases.

### CI Pipeline (`.github/workflows/ci.yml`)
Runs on every push and pull request:
- **Code Quality Checks**:
  - Vulture (dead code detection)
  - Flake8 (linting)
  - MyPy (type checking)
  - Ruff (fast linting)
- **Tests**: Full test suite with coverage reporting
- **Docker Build**: Validates Docker image builds successfully
- **Matrix Testing**: Python 3.11 and 3.12

### Release Pipeline (`.github/workflows/release.yml`)
Automatically triggered when `changelog.md` is updated on main/master:
1. Extracts version from changelog (e.g., `[0.2.1]`)
2. Creates Git tag (e.g., `v0.2.1`)
3. Builds Python package (wheel + source distribution)
4. Creates GitHub Release with changelog notes
5. Builds and pushes Docker image to GitHub Container Registry

**To create a release:**
1. Update `changelog.md` with new version following [Keep a Changelog](https://keepachangelog.com/) format
2. Commit and push to main/master
3. GitHub Actions automatically creates the release

### Pull Request Template
Use `.github/pull_request_template.md` for consistent PR descriptions including:
- Change type and description
- Testing checklist
- Code quality verification
- Documentation updates

## API Reference

### Phase 1
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Liveness probe |
| GET | `/api/metrics/current` | Latest snapshot |
| GET | `/api/metrics/history?interval=5m` | Aggregated history |
| GET | `/api/processes/top?interval=1m` | Top 10 processes |
| GET | `/api/processes/interrupts?interval=1m` | Top 5 IRQ sources |
| GET | `/api/analysis/peaks` | Top CPU peaks |
| GET | `/api/analysis/report?interval=5m` | Synthesis report |
| GET | `/api/analysis/causes?interval=5m` | Top causes |
| GET | `/api/analysis/solutions?interval=5m` | Recommendations |
| GET | `/api/events?interval=5m` | Windows Event Log entries |
| GET | `/api/stats/sample_count` | Total DB samples |
| WS  | `/ws/live` | Real-time 1s feed |

### Phase 2
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/chat/status` | AI provider availability |
| POST | `/api/chat` | Send message, get AI reply |
| GET | `/api/chat/conversations` | List conversations |
| DELETE | `/api/chat/conversations/{id}` | Delete conversation |
| GET | `/api/alerts/rules` | List alert rules |
| POST | `/api/alerts/rules` | Create alert rule |
| PATCH | `/api/alerts/rules/{id}` | Update / toggle rule |
| DELETE | `/api/alerts/rules/{id}` | Delete rule |
| GET | `/api/alerts` | Recent triggered alerts |
| GET | `/api/export/csv?interval=1h` | Download metrics as CSV |
| GET | `/api/export/json?interval=1h` | Download metrics as JSON |
| SSE | `/mcp/sse` | MCP server endpoint |
