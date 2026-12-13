"""MCP client & LangGraph runner for Project 3 (Indian Railways)."""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent

from config import RailwayProjectConfig

RUN_CONFIG = RunnableConfig(recursion_limit=60)
LOCAL_SERVER_PATH = Path(__file__).resolve().parent / "railway_mcp_server.py"


@dataclass
class ToolEvent:
    kind: str
    tool_name: str
    payload: str


@dataclass
class RailwayQueryResult:
    final_text: str
    tool_events: list[ToolEvent] = field(default_factory=list)
    tool_names: list[str] = field(default_factory=list)
    connection_mode: str = "local_stdio"


def normalize_transport(transport: str | None) -> str:
    raw = (transport or "streamable_http").strip().lower()
    return "sse" if raw == "sse" else "streamable_http"


def build_railway_connection(config: RailwayProjectConfig) -> tuple[dict[str, dict[str, Any]], str]:
    """Build either remote HTTP/SSE or built-in local stdio MCP connection."""
    url = config.railway_mcp_url.strip()
    if url:
        conn: dict[str, Any] = {
            "url": url,
            "transport": normalize_transport(config.transport),
        }
        if config.composio_api_key.strip() and "composio.dev" in url.lower():
            conn["headers"] = {"x-api-key": config.composio_api_key.strip()}
        return {"railway": conn}, "remote_http"

    if not config.use_local_mcp_server:
        raise ValueError("Provide a Railway MCP URL or enable the built-in local MCP server.")

    return {
        "railway": {
            "command": sys.executable,
            "args": [str(LOCAL_SERVER_PATH)],
            "transport": "stdio",
        }
    }, "local_stdio"


def load_railway_url_from_cursor(cursor_path: Path | None = None) -> str:
    """Look up a Railway MCP server URL from Cursor's `~/.cursor/mcp.json`."""
    target = cursor_path or (Path.home() / ".cursor" / "mcp.json")
    if not target.exists():
        return ""
    data = json.loads(target.read_text(encoding="utf-8"))
    servers = data.get("mcpServers", {}) if isinstance(data, dict) else {}
    for name, entry in servers.items():
        if "rail" in str(name).lower() and isinstance(entry, dict) and entry.get("url"):
            return str(entry["url"]).strip()
    return ""


def extract_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            item["text"]
            for item in content
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        ]
        return "\n".join(p for p in parts if p.strip())
    return str(content)


def summarize_messages(messages: list[Any]) -> tuple[str, list[ToolEvent]]:
    events: list[ToolEvent] = []
    final_text = ""
    for msg in messages:
        if isinstance(msg, AIMessage):
            for tc in getattr(msg, "tool_calls", None) or []:
                events.append(
                    ToolEvent(
                        kind="call",
                        tool_name=str(tc.get("name", "unknown")),
                        payload=json.dumps(tc.get("args", {}), indent=2, default=str),
                    )
                )
            text = extract_text(msg.content)
            if text.strip():
                final_text = text
        elif isinstance(msg, ToolMessage):
            events.append(
                ToolEvent(
                    kind="result",
                    tool_name=str(getattr(msg, "name", None) or "tool"),
                    payload=extract_text(msg.content),
                )
            )
    return final_text, events


def query_railways_sync(
    config: RailwayProjectConfig,
    user_prompt: str,
    progress_callback: Callable[[str], None] | None = None,
) -> RailwayQueryResult:
    """Run Gemini + Railway MCP ReAct agent."""
    if not config.gemini_api_key.strip():
        raise ValueError("Google AI Studio (Gemini) API Key is required.")

    connections, mode = build_railway_connection(config)

    async def _run() -> RailwayQueryResult:
        if progress_callback:
            label = "built-in local stdio Railway MCP server" if mode == "local_stdio" else "remote Railway MCP server"
            progress_callback(f"Connecting to {label}...")

        client = MultiServerMCPClient(connections)
        tools = await client.get_tools()
        if not tools:
            raise ValueError("No tools were exposed by the Railway MCP server.")

        tool_names = [getattr(t, "name", "unnamed") for t in tools]
        if progress_callback:
            progress_callback(f"Loaded {len(tools)} Railway MCP tool(s). Running Gemini agent...")

        model = ChatGoogleGenerativeAI(
            model=config.gemini_model.strip() or "gemini-3.5-flash-lite",
            google_api_key=config.gemini_api_key.strip(),
        )
        agent = create_react_agent(model, tools)
        sys_msg = SystemMessage(
            content=(
                "You are an Indian Railways assistant using MCP tools. Always call the "
                "appropriate railway tool and clearly note the data_source returned by the tool."
            )
        )
        raw = await agent.ainvoke(
            {"messages": [sys_msg, HumanMessage(content=user_prompt.strip())]},
            config=RUN_CONFIG,
        )

        if progress_callback:
            progress_callback("Railway query completed!")

        messages = raw.get("messages", []) if isinstance(raw, dict) else []
        final_text, events = summarize_messages(messages)
        return RailwayQueryResult(
            final_text=final_text or "Query finished.",
            tool_events=events,
            tool_names=tool_names,
            connection_mode=mode,
        )

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_run())
    finally:
        loop.close()
