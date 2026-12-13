"""Configuration for Project 3: Indian Railways Train Schedule (MCP)."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
RAILWAY_MCP_URL: str = os.getenv("RAILWAY_MCP_URL", "")
COMPOSIO_API_KEY: str = os.getenv("COMPOSIO_API_KEY", "")
MCP_TRANSPORT: str = os.getenv("MCP_TRANSPORT", "streamable_http")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


@dataclass
class RailwayProjectConfig:
    """Runtime settings for Project 3 Indian Railways MCP."""

    gemini_api_key: str = GEMINI_API_KEY
    railway_mcp_url: str = RAILWAY_MCP_URL
    composio_api_key: str = COMPOSIO_API_KEY
    transport: str = MCP_TRANSPORT
    gemini_model: str = GEMINI_MODEL
    use_local_mcp_server: bool = True
