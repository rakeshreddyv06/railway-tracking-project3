"""Prompt builders for Project 3: Indian Railways Train Schedule."""

from __future__ import annotations


def build_railway_prompt(
    mode: str,
    source_station: str = "",
    destination_station: str = "",
    travel_date: str = "",
    train_query: str = "",
    travel_class: str = "SL",
    custom_query: str = "",
) -> str:
    """Build a natural language prompt for the Indian Railways MCP tools."""
    if mode == "Scheduled Trains":
        return (
            f"Give me the {source_station.strip()} to {destination_station.strip()} "
            f"scheduled trains list on {travel_date.strip()}."
        )
    if mode == "Train Info":
        return f"Get detailed train info, route, and schedule for: {train_query.strip()}"
    if mode == "Seat Availability":
        return (
            f"Get seat availability of {train_query.strip()} from {source_station.strip()} "
            f"to {destination_station.strip()} on {travel_date.strip()} for class {travel_class.strip()}."
        )
    if mode == "Live Train Status":
        return (
            f"Get train live status on date: {travel_date.strip()}, "
            f"train: {train_query.strip()}."
        )
    return custom_query.strip()
