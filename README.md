# Project 3 — Indian Railways Train Schedule (MCP)

Standalone Streamlit + LangGraph + Gemini + Indian Railways MCP application for **MCP Mega Workshop Project 3**.

## Features
- Supports **Scheduled Trains**, **Train Info**, **Seat Availability**, **Live Train Status**, and **Custom Queries**
- Works **out of the box** via the included local `stdio` MCP server (`railway_mcp_server.py`) with workshop offline fallback data (Hyderabad ↔ Tirupati, `17406 KRISHNA EXP`, `17230 SABARI EXPRESS`, etc.)
- Seamlessly switches to any remote `RAILWAY_MCP_URL` (Composio / Pipedream / Cursor `~/.cursor/mcp.json`) when provided

## Setup & Run

```powershell
# From d:\Downloads\nextwave\project-3-indian-railways
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Add GEMINI_API_KEY (and optional RAILWAY_MCP_URL) in .env
streamlit run app.py
```

## Tests

```powershell
python -m unittest discover -s tests -v
```
