"""Project 3: Standalone Indian Railways Train Schedule & Live Status (MCP)."""

from __future__ import annotations

import streamlit as st

import config as defaults
from config import RailwayProjectConfig
from mcp_runner import load_railway_url_from_cursor, query_railways_sync
from prompt import build_railway_prompt

st.set_page_config(
    page_title="Project 3 — Indian Railways MCP",
    page_icon="🚆",
    layout="wide",
)

if "p3_railway_url" not in st.session_state:
    st.session_state.p3_railway_url = defaults.RAILWAY_MCP_URL

st.sidebar.header("Project 3 Configuration")

if st.sidebar.button("Import Railway URL from Cursor (~/.cursor/mcp.json)", use_container_width=True):
    found_url = load_railway_url_from_cursor()
    if found_url:
        st.session_state.p3_railway_url = found_url
        st.sidebar.success("Imported Railway MCP URL from Cursor!")
    else:
        st.sidebar.info("No Railway entry found in ~/.cursor/mcp.json.")

gemini_api_key = st.sidebar.text_input(
    "Google API Key (Gemini)",
    value=defaults.GEMINI_API_KEY,
    type="password",
)
gemini_model = st.sidebar.selectbox(
    "Gemini Model",
    options=["gemini-3.5-flash-lite", "gemini-3-flash-preview", "gemini-3.1-pro-preview"],
    index=0,
)
railway_mcp_url = st.sidebar.text_input(
    "Remote Railway MCP URL (Optional)",
    key="p3_railway_url",
    placeholder="Leave empty to use built-in local stdio MCP server",
)
composio_api_key = st.sidebar.text_input(
    "Composio API Key (Optional)",
    value=defaults.COMPOSIO_API_KEY,
    type="password",
)
transport = st.sidebar.selectbox(
    "Remote MCP Transport",
    options=["streamable_http", "sse"],
    index=0 if defaults.MCP_TRANSPORT != "sse" else 1,
)

st.title("Project 3: Indian Railways Train Schedule (MCP)")
if railway_mcp_url.strip():
    st.success("Using remote Indian Railways MCP server URL.")
else:
    st.info(
        "No remote `RAILWAY_MCP_URL` set — running against the built-in local `stdio` "
        "Indian Railways MCP server (`railway_mcp_server.py`) with workshop offline fallback data."
    )

mode = st.selectbox(
    "Query Type",
    options=[
        "Scheduled Trains",
        "Train Info",
        "Seat Availability",
        "Live Train Status",
        "Custom Query",
    ],
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    source_station = st.text_input("From Station", value="Hyderabad")
with c2:
    destination_station = st.text_input("To Station", value="Tirupati")
with c3:
    travel_date = st.text_input("Date (YYYY-MM-DD)", value="2026-12-15")
with c4:
    travel_class = st.selectbox("Class", options=["SL", "3A", "2A", "1A", "3E", "2S"], index=0)

train_query = st.text_input(
    "Train Name or Number",
    value="17230 (SABARI EXPRESS)" if mode == "Live Train Status" else "KRISHNA EXP",
)

custom_query = ""
if mode == "Custom Query":
    custom_query = st.text_area(
        "Custom Railway Prompt",
        placeholder="Ask any Indian Railways schedule, train info, seat, or live status question...",
    )

if st.button("Query Indian Railways MCP", type="primary"):
    if not gemini_api_key.strip():
        st.error("Please enter your Gemini API Key in the sidebar.")
    elif mode == "Custom Query" and not custom_query.strip():
        st.warning("Please enter a custom railway query.")
    else:
        status_box = st.status("Running Railway MCP agent...", expanded=True)
        try:
            cfg = RailwayProjectConfig(
                gemini_api_key=gemini_api_key,
                railway_mcp_url=railway_mcp_url,
                composio_api_key=composio_api_key,
                transport=transport,
                gemini_model=gemini_model,
                use_local_mcp_server=True,
            )
            prompt_text = build_railway_prompt(
                mode=mode,
                source_station=source_station,
                destination_station=destination_station,
                travel_date=travel_date,
                train_query=train_query,
                travel_class=travel_class,
                custom_query=custom_query,
            )
            res = query_railways_sync(
                config=cfg,
                user_prompt=prompt_text,
                progress_callback=lambda m: status_box.write(f"→ {m}"),
            )
            status_box.update(label="Completed!", state="complete", expanded=False)
            st.subheader("Indian Railways Response")
            st.markdown(res.final_text)

            with st.expander(f"Tool Execution Trace ({len(res.tool_events)} events, mode: {res.connection_mode})"):
                st.caption("Available tools: " + ", ".join(res.tool_names))
                for idx, ev in enumerate(res.tool_events, start=1):
                    st.markdown(f"**{idx}. [{ev.kind.upper()}] `{ev.tool_name}`**")
                    st.code(ev.payload, language="json" if ev.kind == "call" else "text")
        except Exception as exc:
            status_box.update(label="Failed", state="error", expanded=True)
            st.error(f"Error: {exc}")
