"""Side work (vet-venue-map-work): check which venue calendars really draw their shows from Tockify, and read the
public Tockify event feed for each one.

Reads only: each venue's calendar page, tockify.com/robots.txt, the Tockify embed's tag options and its public event
feed (no key, no sign-in). Uses the project's polite Fetcher (User-Agent, throttle, robots logged).
Writes sidework/tockify/probe_out/<venue_id>.json. No commits.
Usage: python -m sidework.tockify.probe
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from musicmap.venuesite.adapters import Ctx

# venue_id: (name, calendar page, Tockify calendar names seen in the inventory's browser pass)
VENUES = {
    "v_9108599545d3": ("Seeds", "https://seedsbrooklyn.org/calendar/", ["seeds.calendar"]),
    "v_def0d2f5a0e7": ("The Red Lion", "https://redlionnyc.com/live-music/", ["redlionnyc"]),
    "v_e22744a95884": ("Sunny's", "https://www.sunnysredhook.com/calendar2/", ["sunnysmusic"]),
    "v_e0df298f0cce": ("Broadway United Church of Christ", "https://www.broadwayucc.org/events", []),
}
OUT = Path(__file__).parent / "probe_out"
CAL_RX = re.compile(r"""data-tockify-calendar=["']([^"']+)["']|tockify\.com/([\w.-]+)/(?:agenda|monthly|pinboard|""" 
                    r"""tiles|detail|embed|calendar)""", re.I)


def probe(vid: str, name: str, url: str, known: list[str]) -> dict:
    ctx = Ctx(vid, min_interval=2.0)
    p = ctx.get(url, max_age_h=None)
    body = p.body or ""
    rec = {"venue_id": vid, "name": name, "url": url, "status": p.status, "final_url": p.url, "bytes": len(body)}
    rec["tockify_snippets"] = [re.sub(r"\s+", " ", body[max(0, m.start() - 200): m.end() + 300])
                               for m in re.finditer(r"tockify", body, re.I)][:8]
    cals = []
    for a, b in CAL_RX.findall(body):
        c = a or b
        if c and c.lower() not in ("api", "embed", "tkf") and c not in cals:
            cals.append(c)
    rec["calendars_in_page"] = cals
    rec["iframes"] = re.findall(r"""<iframe[^>]+src=["']([^"']+)""", body, re.I)[:10]
    feeds = {}
    now_ms = int(time.time() * 1000)
    for cal in dict.fromkeys(cals + known):
        entry = {}
        q = ctx.get(f"https://tockify.com/api/tagoptions/{cal}", max_age_h=None)
        entry["tagoptions"] = {"status": q.status, "head": (q.body or "")[:3000]}
        q = ctx.get("https://tockify.com/api/ngevent", params={"calname": cal, "max": 200, "startms": now_ms},
                    max_age_h=None)
        t = q.body or ""
        e = {"status": q.status, "url": q.url, "bytes": len(t), "head": t[:4000]}
        try:
            j = json.loads(t)
            e["top_keys"] = list(j.keys()) if isinstance(j, dict) else f"list[{len(j)}]"
            evs = j.get("events") or []
            e["n_events"] = len(evs)
            e["meta"] = j.get("metaData")
            e["events"] = evs          # whole feed kept for the schema check
        except Exception as ex:  # noqa: BLE001
            e["parse_error"] = str(ex)[:200]
        entry["ngevent"] = e
        feeds[cal] = entry
    rec["feeds"] = feeds
    rec["stats"] = ctx.stats
    rec["robots_disallowed"] = ctx.disallowed
    return rec


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rb = Ctx("tockify_robots", min_interval=2.0).get("https://tockify.com/robots.txt", max_age_h=None)
    (OUT / "tockify_robots.txt").write_text(f"status {rb.status}\n{rb.body or ''}")
    for vid, (name, url, known) in VENUES.items():
        try:
            rec = probe(vid, name, url, known)
        except Exception as ex:  # noqa: BLE001
            rec = {"venue_id": vid, "error": repr(ex)}
        (OUT / f"{vid}.json").write_text(json.dumps(rec, indent=1, default=str))
        f = rec.get("feeds") or {}
        print(vid, name, rec.get("status"), "cals in page:", rec.get("calendars_in_page"),
              {c: (v["ngevent"].get("status"), v["ngevent"].get("n_events")) for c, v in f.items()})


if __name__ == "__main__":
    main()
