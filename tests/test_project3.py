"""Unit tests for Project 3: Indian Railways Train Schedule."""

from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from langchain_core.messages import AIMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient

from config import RailwayProjectConfig
from mcp_runner import build_railway_connection, query_railways_sync
from prompt import build_railway_prompt
from railway_mcp_server import (
    get_scheduled_trains,
    get_seat_availability,
    get_train_info,
    get_train_live_status,
)


class TestProject3Railways(unittest.TestCase):
    def test_local_railway_tools_return_workshop_trains(self) -> None:
        sched = get_scheduled_trains("Hyderabad", "Tirupati", "2026-12-15")
        self.assertGreaterEqual(sched["count"], 3)
        self.assertIn("local_workshop_dataset", sched["data_source"])

        info = get_train_info("KRISHNA EXP")
        self.assertTrue(info["found"])
        self.assertEqual(info["train_number"], "17406")

        avail = get_seat_availability("KRISHNA EXP", "Hyderabad", "Tirupati", "2026-12-15")
        self.assertTrue(avail["found"])
        self.assertIn("SL", avail["availability_by_class"])

        live = get_train_live_status("17230", "2026-12-15")
        self.assertTrue(live["found"])
        self.assertIn("status", live)

    def test_stdio_mcp_server_discovers_all_4_tools(self) -> None:
        cfg = RailwayProjectConfig(use_local_mcp_server=True)
        conns, mode = build_railway_connection(cfg)
        self.assertEqual(mode, "local_stdio")

        async def _list() -> list[str]:
            client = MultiServerMCPClient(conns)
            tools = await client.get_tools()
            return [t.name for t in tools]

        loop = asyncio.new_event_loop()
        try:
            names = loop.run_until_complete(_list())
        finally:
            loop.close()

        self.assertEqual(
            set(names),
            {
                "get_scheduled_trains",
                "get_train_info",
                "get_seat_availability",
                "get_train_live_status",
            },
        )

    def test_prompt_builder_and_query_mocked(self) -> None:
        p = build_railway_prompt(
            mode="Scheduled Trains",
            source_station="Hyderabad",
            destination_station="Tirupati",
            travel_date="2026-12-15",
        )
        self.assertIn("Hyderabad to Tirupati", p)

        tool = MagicMock()
        tool.name = "get_scheduled_trains"
        client = MagicMock()
        client.get_tools = AsyncMock(return_value=[tool])
        agent = MagicMock()
        agent.ainvoke = AsyncMock(
            return_value={
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[{"name": "get_scheduled_trains", "args": {}, "id": "1"}],
                    ),
                    ToolMessage(content="3 trains found", tool_call_id="1", name="get_scheduled_trains"),
                    AIMessage(content="Found 17406 KRISHNA EXP, 12797 VENKATADRI EXP, 12764 PADMAVATHI EXP."),
                ]
            }
        )

        cfg = RailwayProjectConfig(gemini_api_key="test_key")
        with (
            patch("mcp_runner.MultiServerMCPClient", return_value=client),
            patch("mcp_runner.ChatGoogleGenerativeAI", return_value=MagicMock()),
            patch("mcp_runner.create_react_agent", return_value=agent),
        ):
            res = query_railways_sync(cfg, p)

        self.assertIn("KRISHNA EXP", res.final_text)
        self.assertEqual(res.connection_mode, "local_stdio")


if __name__ == "__main__":
    unittest.main()
