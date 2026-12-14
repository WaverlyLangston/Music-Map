"""Side work (vet-venue-map-work): read the AEG data files found by probe.py in full and summarise their shape.

For each file: meta, event count, which venues it holds, every event key, one full example event (long text cut),
and the December events of each venue with the fields a collector needs. Writes sidework/aeg/schema_out/*.json.
Usage: python -m sidework.aeg.schema
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from musicmap.venuesite.adapters import Ctx

BASE = "https://aegwebprod.blob.core.windows.net/json/"
FILES = {
    "racket_264": BASE + "events/264/events.json",
    "websterhall_85": BASE + "events/85/events.json",
    "bowery_208lbnmkq5": BASE + "resources/8/events/208lbnmkq5/events.json",
    "bowery_7301mbln09": BASE + "resources/8/events/7301mbln09/events.json",
    "bowery_list_pmozzb7wod": BASE + "resources/8/lists/pmozzb7wod/lists.json",
}
OUT = Path(__file__).parent / "schema_out"


def cut(v, n=300):
    if isinstance(v, str):
        return v[:n]
    if isinstance(v, dict):
        return {k: cut(x, n) for k, x in v.items() if k != "media"}
    if isinstance(v, list):
        return [cut(x, n) for x in v[:5]]
    return v


def brief(e):
    t = e.get("title") or {}
    tk = e.get("ticketing") or {}
    v = e.get("venue") or {}
    return {
        "eventId": e.get("eventId"), "when": e.get("eventDateTime"), "doors": e.get("doorDateTime"),
        "dateOnly": e.get("dateOnly"), "hideEventTime": e.get("hideEventTime"),
        "headliners": t.get("headlinersText"), "supporting": t.get("supportingText"), "tour": t.get("tour"),
        "presentedBy": t.get("presentedByText"), "eventTitle": t.get("eventTitleText"),
        "age": e.get("age"), "status": tk.get("status"), "statusId": tk.get("statusId"),
        "ticketURL": tk.get("ticketURL"), "url": tk.get("url"),
        "low": e.get("ticketPriceLow"), "high": e.get("ticketPriceHigh"), "price": e.get("ticketPrice"),
        "doorLow": e.get("doorPriceLow"), "doorHigh": e.get("doorPriceHigh"),
        "venue": v.get("title"), "venueId": v.get("venueId"), "room": e.get("room") or e.get("venueRoom"),
        "active": e.get("active"), "publishStatus": e.get("publishStatus"),
        "assoc_headliners": [a.get("name") if isinstance(a, dict) else a for a in (e.get("associations") or {}).get("headliners", [])][:6],
        "assoc_support": [a.get("name") if isinstance(a, dict) else a for a in (e.get("associations") or {}).get("supportingActs", [])][:6],
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = Ctx("v_sidework_aeg", min_interval=2.0)
    for key, url in FILES.items():
        p = ctx.get(url, max_age_h=None)
        rec = {"url": url, "status": p.status, "bytes": len(p.body or "")}
        try:
            j = json.loads(p.body or "")
        except Exception as ex:
            rec["error"] = repr(ex)
            (OUT / f"{key}.json").write_text(json.dumps(rec, indent=1))
            continue
        evs = j.get("events") or j.get("results") or []
        rec["meta"] = j.get("meta")
        rec["n_events"] = len(evs)
        rec["venues"] = Counter(f"{(e.get('venue') or {}).get('venueId')}|{(e.get('venue') or {}).get('title')}" for e in evs).most_common()
        keys = Counter()
        for e in evs:
            keys.update(e.keys())
        rec["event_keys"] = keys.most_common()
        rec["status_values"] = Counter((e.get("ticketing") or {}).get("status") for e in evs).most_common()
        rec["age_values"] = Counter(e.get("age") for e in evs).most_common()
        rec["example"] = cut(evs[0]) if evs else None
        dec = [brief(e) for e in evs if str(e.get("eventDateTime", "")).startswith("2026-12")]
        rec["december"] = sorted(dec, key=lambda b: (str(b["venue"]), str(b["when"])))
        rec["dates_range"] = [min((e.get("eventDateTime") or "") for e in evs), max((e.get("eventDateTime") or "") for e in evs)] if evs else None
        (OUT / f"{key}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        print(key, p.status, rec["n_events"], rec["meta"])


if __name__ == "__main__":
    main()
