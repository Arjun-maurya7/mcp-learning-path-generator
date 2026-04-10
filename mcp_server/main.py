"""
FastAPI + FastMCP server entry point.

Exposes YouTube, Google Drive, and Notion tools via the MCP protocol
over Streamable HTTP transport, mounted at /mcp.

Run with: uvicorn mcp_server.main:app --host 0.0.0.0 --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastmcp import FastMCP

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ─── Create the MCP server ───────────────────────────────────────────
mcp = FastMCP("learning-path-tools")

# ─── Register tools from tool modules ────────────────────────────────
# We import the tool functions and register them with FastMCP
from mcp_server.tools.youtube import (
    search_youtube_videos,
    create_youtube_playlist,
    add_video_to_youtube_playlist,
)
from mcp_server.tools.drive import create_drive_document
from mcp_server.tools.notion import create_notion_page

mcp.tool()(search_youtube_videos)
mcp.tool()(create_youtube_playlist)
mcp.tool()(add_video_to_youtube_playlist)
mcp.tool()(create_drive_document)
mcp.tool()(create_notion_page)

logger.info("Registered MCP tools: search_youtube_videos, create_youtube_playlist, "
            "add_video_to_youtube_playlist, create_drive_document, create_notion_page")

# ─── Build the MCP ASGI sub-app FIRST (needed for lifespan) ─────────
# stateless_http=True avoids session tracking issues when mounted.
# path="/" avoids double-pathing (mount at /mcp + internal /mcp → /mcp/mcp).
mcp_app = mcp.http_app(path="/", transport="streamable-http", stateless_http=True)

# ─── Create FastAPI app ──────────────────────────────────────────────
# Use combine_lifespans to merge our custom lifespan with MCP's required
# lifespan (initializes StreamableHTTPSessionManager task group).
from fastmcp.utilities.lifespan import combine_lifespans


@asynccontextmanager
async def custom_lifespan(app: FastAPI):
    """Custom lifespan for logging."""
    logger.info("MCP Tool Server starting up...")
    logger.info("MCP endpoint available at: /mcp")
    yield
    logger.info("MCP Tool Server shutting down...")


combined_lifespan = combine_lifespans(custom_lifespan, mcp_app.lifespan)

app = FastAPI(
    title="Learning Path MCP Tool Server",
    description="Self-hosted MCP server providing YouTube, Google Drive, and Notion tools",
    version="1.0.0",
    lifespan=combined_lifespan,
)

# ─── Mount MCP server at /mcp ────────────────────────────────────────
app.mount("/mcp", mcp_app)


# ─── Health check endpoint ───────────────────────────────────────────
@app.get("/health")
async def health_check():
    """Health check endpoint to verify the server is running."""
    return JSONResponse(
        content={
            "status": "healthy",
            "server": "learning-path-tools",
            "mcp_endpoint": "/mcp",
            "tools": [
                "search_youtube_videos",
                "create_youtube_playlist",
                "add_video_to_youtube_playlist",
                "create_drive_document",
                "create_notion_page",
            ],
        }
    )


# ─── Run directly ────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    from mcp_server.config import settings

    uvicorn.run(
        "mcp_server.main:app",
        host=settings.MCP_SERVER_HOST,
        port=settings.MCP_SERVER_PORT,
        reload=True,
    )
