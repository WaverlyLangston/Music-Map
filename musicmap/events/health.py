"""Venue health check: flag venues whose upcoming-event count drops to zero or whose parser fails."""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd

from .. import config


def run() -> dict:
    V = pd.read_parquet(config.DATA / "venues.parquet")
    E = pd.read_parquet(config.DATA / "events.parquet")
    PL = pd.read_parquet(config.DATA / "parser_log.parquet") if (config.DATA / "parser_log.parquet").exists() else pd.DataFrame(columns=["venue_id", "ok", "n", "why"])
    hp = config.DATA / "venue_health.parquet"
    prev = pd.read_parquet(hp) if hp.exists() else pd.DataFrame(columns=["venue_id", "checked_at", "upcoming_events"])
    last = prev.sort_values("checked_at").groupby("venue_id")["upcoming_events"].last().to_dict() if len(prev) else {}
    now = datetime.now(config.TZ)
    horizon = (now + timedelta(days=14)).date()
    up = E[(E["event_day"] >= now.date()) & (E["event_day"] <= horizon) & (E["status"] != "cancelled")] \
        .groupby("venue_id").size().to_dict()
    pl = PL.set_index("venue_id").to_dict("index")
    rows = []
    for v in V.itertuples():
        n = int(up.get(v.venue_id, 0))
        p = pl.get(v.venue_id)
        parser_ok = None if p is None else bool(p["ok"])
        flags = []
        if n == 0:
            flags.append("dropped_to_zero" if last.get(v.venue_id, 0) > 0 else "zero_upcoming")
        if p is not None and not p["ok"]:
            flags.append("parser_failed")
        rows.append({"venue_id": v.venue_id, "checked_at": pd.Timestamp(now).tz_convert("UTC"), "upcoming_events": n,
                     "parser_ok": parser_ok, "flag": ",".join(flags) or None,
                     "detail": None if p is None else f"{p['why']} ({p['n']} kept)"})
    H = pd.DataFrame(rows)
    keep = prev[pd.to_datetime(prev["checked_at"], utc=True) > pd.Timestamp(now - timedelta(days=60)).tz_convert("UTC")] if len(prev) else prev
    pd.concat([keep, H], ignore_index=True).to_parquet(hp, index=False)
    flagged = H[H["flag"].notna()].merge(V[["venue_id", "name"]], on="venue_id")
    lines = ["# Venue health", f"_checked {now:%Y-%m-%d %H:%M} ET_", "",
             f"{len(H)} venues · {int((H['upcoming_events']>0).sum())} with upcoming events (14 days) · {len(flagged)} flagged", "",
             "| venue | upcoming | flag | detail |", "|---|---|---|---|"]
    lines += [f"| {r.name} | {r.upcoming_events} | {r.flag} | {r.detail or ''} |" for r in flagged.sort_values("flag").itertuples()]
    (config.ROOT / "docs").mkdir(exist_ok=True)
    (config.ROOT / "docs" / "health.md").write_text("\n".join(lines) + "\n")
    return {"venues": len(H), "with_upcoming": int((H["upcoming_events"] > 0).sum()),
            "flags": H["flag"].fillna("ok").value_counts().to_dict()}
