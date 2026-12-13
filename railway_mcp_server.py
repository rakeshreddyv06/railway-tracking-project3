"""Built-in local stdio MCP server for Project 3: Indian Railways Train Schedule.

Provides the 4 workshop railway tools (`get_scheduled_trains`, `get_train_info`,
`get_seat_availability`, `get_train_live_status`) using a local reference
dataset so the MCP pipeline runs out of the box even without an external
RAILWAY_MCP_URL. Every response clearly states its data_source.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("indian-railways-mcp")

DATA_SOURCE_NOTE = (
    "local_workshop_dataset (offline fallback data; configure RAILWAY_MCP_URL "
    "for live IRCTC / NTES feeds)"
)

TRAINS_DB: list[dict[str, Any]] = [
    {
        "train_number": "17406",
        "train_name": "KRISHNA EXP",
        "from_station": "Adilabad",
        "from_code": "ADB",
        "passes_through": ["Hyderabad", "Secunderabad", "Kazipet", "Vijayawada", "Gudur", "Renigunta", "Tirupati"],
        "to_station": "Tirupati",
        "to_code": "TPTY",
        "departure": "06:00",
        "arrival": "21:30",
        "classes": ["2A", "3A", "SL", "2S"],
        "seat_availability": {"SL": "AVAILABLE-0042", "3A": "AVAILABLE-0014", "2A": "RAC-4"},
        "live_status": {
            "current_station": "Vijayawada Jn (BZA)",
            "delay_minutes": 12,
            "status": "Running 12 mins late; expected arrival at Tirupati on schedule +/- 10 mins.",
        },
    },
    {
        "train_number": "17230",
        "train_name": "SABARI EXPRESS",
        "from_station": "Secunderabad",
        "from_code": "SC",
        "passes_through": ["Hyderabad", "Secunderabad", "Nalgonda", "Guntur", "Tenali", "Tirupati", "Ernakulam", "Thiruvananthapuram"],
        "to_station": "Thiruvananthapuram Central",
        "to_code": "TVC",
        "departure": "12:20",
        "arrival": "18:20 (+1 day)",
        "classes": ["2A", "3A", "3E", "SL"],
        "seat_availability": {"SL": "WL-11", "3A": "AVAILABLE-0006", "2A": "AVAILABLE-0002"},
        "live_status": {
            "current_station": "Guntur Jn (GNT)",
            "delay_minutes": 5,
            "status": "Running on time (5 mins minor delay near Guntur Jn).",
        },
    },
    {
        "train_number": "12797",
        "train_name": "VENKATADRI EXPRESS",
        "from_station": "Kacheguda (Hyderabad)",
        "from_code": "KCG",
        "passes_through": ["Hyderabad", "Kacheguda", "Mahbubnagar", "Kurnool", "Dhone", "Kadapa", "Renigunta", "Tirupati", "Chittoor"],
        "to_station": "Chittoor",
        "to_code": "CTO",
        "departure": "20:05",
        "arrival": "08:50 (+1 day)",
        "classes": ["1A", "2A", "3A", "SL"],
        "seat_availability": {"SL": "AVAILABLE-0088", "3A": "AVAILABLE-0021", "2A": "AVAILABLE-0009"},
        "live_status": {
            "current_station": "Kurnool City (KRNT)",
            "delay_minutes": 0,
            "status": "On time.",
        },
    },
    {
        "train_number": "12764",
        "train_name": "PADMAVATHI EXPRESS",
        "from_station": "Secunderabad (Hyderabad)",
        "from_code": "SC",
        "passes_through": ["Hyderabad", "Secunderabad", "Kazipet", "Warangal", "Vijayawada", "Nellore", "Tirupati"],
        "to_station": "Tirupati",
        "to_code": "TPTY",
        "departure": "18:30",
        "arrival": "07:10 (+1 day)",
        "classes": ["1A", "2A", "3A", "SL"],
        "seat_availability": {"SL": "AVAILABLE-0035", "3A": "AVAILABLE-0018", "2A": "AVAILABLE-0005"},
        "live_status": {
            "current_station": "Nellore (NLR)",
            "delay_minutes": 8,
            "status": "Running 8 mins late.",
        },
    },
    {
        "train_number": "12952",
        "train_name": "MUMBAI RAJDHANI",
        "from_station": "New Delhi",
        "from_code": "NDLS",
        "passes_through": ["New Delhi", "Kota", "Vadodara", "Surat", "Mumbai Central"],
        "to_station": "Mumbai Central",
        "to_code": "MMCT",
        "departure": "16:55",
        "arrival": "08:35 (+1 day)",
        "classes": ["1A", "2A", "3A"],
        "seat_availability": {"3A": "AVAILABLE-0012", "2A": "RAC-2", "1A": "AVAILABLE-0003"},
        "live_status": {
            "current_station": "Kota Jn (KOTA)",
            "delay_minutes": 0,
            "status": "On time.",
        },
    },
]


def _match_station(train: dict[str, Any], station_query: str) -> bool:
    q = station_query.strip().lower()
    if not q:
        return True
    haystack = " ".join(
        [
            train["from_station"],
            train["from_code"],
            train["to_station"],
            train["to_code"],
            *train["passes_through"],
        ]
    ).lower()
    return q in haystack


def _find_train(train_query: str) -> dict[str, Any] | None:
    q = train_query.strip().lower()
    for train in TRAINS_DB:
        if (
            q in train["train_number"].lower()
            or q in train["train_name"].lower()
            or train["train_number"].lower() in q
            or train["train_name"].lower() in q
        ):
            return train
    return None


@mcp.tool()
def get_scheduled_trains(
    source_station: str,
    destination_station: str,
    travel_date: str,
) -> dict[str, Any]:
    """Get scheduled trains between a source and destination station for a given date."""
    matches = [
        {
            "train_number": t["train_number"],
            "train_name": t["train_name"],
            "from": f"{t['from_station']} ({t['from_code']})",
            "to": f"{t['to_station']} ({t['to_code']})",
            "departure": t["departure"],
            "arrival": t["arrival"],
            "classes": t["classes"],
        }
        for t in TRAINS_DB
        if _match_station(t, source_station) and _match_station(t, destination_station)
    ]
    return {
        "data_source": DATA_SOURCE_NOTE,
        "query": {
            "source_station": source_station,
            "destination_station": destination_station,
            "travel_date": travel_date,
        },
        "count": len(matches),
        "trains": matches,
    }


@mcp.tool()
def get_train_info(train_query: str) -> dict[str, Any]:
    """Get detailed route, schedule, and classes for a train by name or number."""
    train = _find_train(train_query)
    if not train:
        return {
            "data_source": DATA_SOURCE_NOTE,
            "found": False,
            "message": f"No train matched '{train_query}' in local dataset.",
            "available_samples": [f"{t['train_number']} {t['train_name']}" for t in TRAINS_DB],
        }
    return {
        "data_source": DATA_SOURCE_NOTE,
        "found": True,
        "train_number": train["train_number"],
        "train_name": train["train_name"],
        "origin": f"{train['from_station']} ({train['from_code']})",
        "destination": f"{train['to_station']} ({train['to_code']})",
        "departure": train["departure"],
        "arrival": train["arrival"],
        "route": train["passes_through"],
        "classes": train["classes"],
    }


@mcp.tool()
def get_seat_availability(
    train_query: str,
    source_station: str = "Hyderabad",
    destination_station: str = "Tirupati",
    travel_date: str = "2026-12-15",
    travel_class: str = "SL",
) -> dict[str, Any]:
    """Check seat availability for a train between two stations on a travel date."""
    train = _find_train(train_query)
    if not train:
        return {
            "data_source": DATA_SOURCE_NOTE,
            "found": False,
            "message": f"No train matched '{train_query}' in local dataset.",
        }
    return {
        "data_source": DATA_SOURCE_NOTE,
        "found": True,
        "train": f"{train['train_number']} {train['train_name']}",
        "route": f"{source_station} -> {destination_station}",
        "travel_date": travel_date,
        "requested_class": travel_class,
        "availability_by_class": train["seat_availability"],
    }


@mcp.tool()
def get_train_live_status(train_query: str, travel_date: str) -> dict[str, Any]:
    """Get live running status, current station, and delay info for a train."""
    train = _find_train(train_query)
    if not train:
        return {
            "data_source": DATA_SOURCE_NOTE,
            "found": False,
            "message": f"No train matched '{train_query}' in local dataset.",
        }
    return {
        "data_source": DATA_SOURCE_NOTE,
        "found": True,
        "train": f"{train['train_number']} {train['train_name']}",
        "travel_date": travel_date,
        **train["live_status"],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
