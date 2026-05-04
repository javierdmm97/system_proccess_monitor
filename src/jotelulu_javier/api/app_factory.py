"""FastAPI application factory."""

import logging
import mimetypes
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from jotelulu_javier.api.lifespan import lifespan
from jotelulu_javier.api.routers import analysis, events, health, metrics, processes
from jotelulu_javier.api.routers import chat, alerts, export
from jotelulu_javier.api.websocket import websocket_endpoint
from jotelulu_javier.config import settings

logger = logging.getLogger(__name__)

_FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
_TEMPLATES_DIR = _FRONTEND_DIR / "templates"
_STATIC_DIR = _FRONTEND_DIR / "static"
_INDEX_HTML = _TEMPLATES_DIR / "index.html"


def create_app() -> FastAPI:
    # Windows registry maps .js → text/plain; fix MIME types before StaticFiles
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    mimetypes.add_type("text/html", ".html")

    app = FastAPI(
        title="System Process Monitor",
        version="0.2.0",
        description="Real-time OS process monitoring dashboard with AI analysis",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )

    # Phase 1 routers
    app.include_router(health.router)
    app.include_router(metrics.router)
    app.include_router(processes.router)
    app.include_router(analysis.router)
    app.include_router(events.router)

    # Phase 2 routers
    app.include_router(chat.router)
    app.include_router(alerts.router)
    app.include_router(export.router)

    @app.websocket("/ws/live")
    async def ws_live(websocket: WebSocket) -> None:
        await websocket_endpoint(websocket)

    # MCP server (optional — graceful degradation if mcp package absent)
    if settings.mcp_enabled:
        try:
            from jotelulu_javier.mcp.server import build_mcp_app, is_available

            if is_available():
                mcp_asgi = build_mcp_app()
                if mcp_asgi is not None:
                    app.mount("/mcp", mcp_asgi)
                    logger.info("MCP server mounted at /mcp")
        except Exception as exc:
            logger.warning("MCP server could not be mounted: %s", exc)

    if _STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    @app.get("/")
    async def root() -> FileResponse:
        return FileResponse(str(_INDEX_HTML), media_type="text/html")

    @app.get("/chat")
    async def chat_page() -> FileResponse:
        return FileResponse(str(_TEMPLATES_DIR / "chat.html"), media_type="text/html")

    @app.get("/alerts")
    async def alerts_page() -> FileResponse:
        return FileResponse(
            str(_TEMPLATES_DIR / "alerts.html"), media_type="text/html"
        )

    return app
