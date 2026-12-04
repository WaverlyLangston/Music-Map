"""Venue corrections for event observations whose listed venue is an umbrella label.

data/events/corrections/ticket_venue.parquet (step `ticketvenue`) records the room each SmallsLIVE ticket page names.
`ticket_venue_map()` returns {event_obs_id: room} for observations whose listed venue differs from that room; the
event dedupe prep and the linking prep use the room name and drop the umbrella's venue ids, URL, BIN and address.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TV = ROOT / "data/events/corrections/ticket_venue.parquet"
# addresses the ticket pages state (Jazzcultural's page gives its street address; Mezzrow's and Smalls' pages don't)
PAGE_ADDRESS = {"Jazzcultural": "349 W 46th St, New York, NY 10036"}


def ticket_venue_table() -> pd.DataFrame:
    if not TV.exists():
        return pd.DataFrame(columns=["event_obs_id", "venue_on_page", "ticket_url", "evidence"])
    return pd.read_parquet(TV)


def ticket_venue_map(listed: dict | None = None) -> dict:
    """{event_obs_id: room}; with `listed` ({event_obs_id: listed venue name}) only where the room differs."""
    t = ticket_venue_table()
    t = t[t.venue_on_page.notna()]
    m = dict(zip(t.event_obs_id, t.venue_on_page))
    if listed is None:
        return m
    norm = lambda s: "".join(ch for ch in str(s).lower() if ch.isalnum())  # noqa: E731
    return {k: v for k, v in m.items() if k in listed and norm(v) not in norm(listed[k]) and norm(listed[k]) not in norm(v)}
