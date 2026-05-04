"""MCP server using FastMCP, mounted as an SSE sub-app in FastAPI."""

import logging
from typing import Any

logger = logging.getLogger(__name__)

try:
    from mcp.server.fastmcp import FastMCP

    _MCP_AVAILABLE = True
except ImportError:
    _MCP_AVAILABLE = False
    logger.info("mcp package not installed; MCP server disabled")


def is_available() -> bool:
    return _MCP_AVAILABLE


def build_mcp_app() -> Any | None:
    """Return an ASGI app for the MCP server, or None if unavailable."""
    if not _MCP_AVAILABLE:
        return None

    from jotelulu_javier.mcp.tools import get_system_summary, query_history

    mcp = FastMCP(
        name="System Process Monitor",
        instructions=(
            "This MCP server exposes real-time Windows OS metrics. "
            "Use get_system_summary for the latest snapshot and top causes. "
            "Use query_history to retrieve aggregated historical data."
        ),
    )

    @mcp.tool(
        description=(
            "Get the current system performance snapshot including CPU, RAM,"
            " top processes, and detected bottleneck causes."
        )
    )
    async def get_system_summary_tool() -> dict[str, Any]:
        return await get_system_summary()

    @mcp.tool(
        description=(
            "Query historical CPU metrics for a time interval."
            " Valid intervals: 1m, 5m, 15m, 30m, 1h, 6h, 24h, 7d, 30d."
        )
    )
    async def query_history_tool(interval: str = "5m") -> dict[str, Any]:
        return await query_history(interval)

    try:
        return mcp.http_app(transport="sse")  # type: ignore[attr-defined]
    except Exception:
        # Older mcp versions use sse_app()
        try:
            return mcp.sse_app()  # type: ignore[attr-defined]
        except Exception as exc:
            logger.warning("Could not create MCP ASGI app: %s", exc)
            return None
