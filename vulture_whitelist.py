# Vulture whitelist — names that appear unused but are referenced at runtime.
#
# FastAPI route handlers registered via @app.get / @app.websocket are invoked
# by the framework, not by direct calls, so vulture cannot see the usage.
# Pydantic @field_validator methods are called by the validation machinery.
# MCP tool handlers are registered via @mcp.tool() decorators.
#
# Convention: bare attribute access counts as a "use" for vulture.

from jotelulu_javier.api.app_factory import create_app
from jotelulu_javier.mcp.server import build_mcp_app

create_app  # entry point called by uvicorn via factory string
build_mcp_app  # mounted by create_app at runtime
