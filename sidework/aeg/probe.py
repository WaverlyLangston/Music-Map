"""Side work (vet-venue-map-work): find where the AEG Presents widget on each venue's calendar page gets its data.

Reads only: the venue's calendar page, the scripts it loads, and any AEG data file those name. Uses the project's
polite Fetcher (User-Agent, throttle, robots logged). Writes sidework/aeg/probe_out/<venue_id>.json. No commits.
Usage: python -m sidework.aeg.probe
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

from musicmap.venuesite.adapters import Ctx

VENUES = {
    "v_39e6f4e3e6d2": ("Racket", "https://racketnyc.com/calendar/"),
    "v_34b63fdbb102": ("Webster Hall", "https://www.websterhall.com/shows/"),
    "v_2878a01838e8": ("Brooklyn Steel", "https://www.bowerypresents.com/venues/Brooklyn-Steel"),
    "v_75d36b4d8d44": ("Terminal 5", "https://www.terminal5nyc.com/calendar"),
}
OUT = Path(__file__).parent / "probe_out"
AEG_RX = re.compile(r"""https?://[\w.-]*aeg[\w.-]*/[^\s"'<>\\)]+|https?://aegwebprod[^\s"'<>\\)]+""", re.I)
JSONISH_RX = re.compile(r"""["'`]([^"'`\s]{0,120}(?:events?\.json|/json/[^"'`\s]{0,80}|/api/[^"'`\s]{0,80}))["'`]""", re.I)


def probe(vid: str, name: str, url: str) -> dict:
    ctx = Ctx(vid, min_interval=2.0)
    p = ctx.get(url, max_age_h=None)
    body = p.body or ""
    rec = {"venue_id": vid, "name": name, "url": url, "status": p.status, "final_url": p.url, "bytes": len(body)}
    scripts = re.findall(r"""<script[^>]+src=["']([^"']+)""", body, re.I)
    rec["scripts"] = [urljoin(p.url, s) for s in scripts]
    rec["aeg_urls_in_page"] = sorted(set(AEG_RX.findall(body)))[:40]
    rec["jsonish_in_page"] = sorted(set(JSONISH_RX.findall(body)))[:40]
    rec["data_attrs"] = sorted(set(re.findall(r"""data-[\w-]*(?:venue|aeg|event|widget|id)[\w-]*=["'][^"']{0,80}["']""", body, re.I)))[:40]
    snips = []
    for m in re.finditer(r"aeg|venueId|venue_id|eventsWidget|calendar", body, re.I):
        s = body[max(0, m.start() - 150): m.end() + 250]
        if "<script" in body[max(0, m.start() - 3000): m.start()] and len(snips) < 12:
            snips.append(re.sub(r"\s+", " ", s))
    rec["inline_snippets"] = snips
    js_hits = {}
    for s in rec["scripts"]:
        host = urlparse(s).netloc
        if not any(k in s.lower() for k in ("aeg", "widget", "event", "calendar", "theme", "main", "app")) \
                and host != urlparse(p.url).netloc:
            continue
        if len(js_hits) >= 8:
            break
        q = ctx.get(s, max_age_h=None)
        t = q.body or ""
        hits = sorted(set(AEG_RX.findall(t)))[:20] + sorted(set(JSONISH_RX.findall(t)))[:20]
        ctxs = [re.sub(r"\s+", " ", t[max(0, m.start() - 200): m.end() + 200])
                for m in re.finditer(r"aegwebprod|events\.json|/json/", t)][:6]
        js_hits[s] = {"status": q.status, "bytes": len(t), "hits": hits, "contexts": ctxs}
    rec["script_hits"] = js_hits
    data = {}
    cands = [u for u in rec["aeg_urls_in_page"] if "json" in u.lower()]
    for v in js_hits.values():
        cands += [h for h in v["hits"] if h.startswith("http") and "json" in h.lower() and "{" not in h]
    for u in list(dict.fromkeys(cands))[:6]:
        q = ctx.get(u, max_age_h=None)
        t = q.body or ""
        entry = {"status": q.status, "bytes": len(t), "head": t[:6000]}
        try:
            j = json.loads(t)
            entry["top_keys"] = list(j.keys())[:30] if isinstance(j, dict) else f"list[{len(j)}]"
        except Exception:
            pass
        data[u] = entry
    rec["data_files"] = data
    rec["stats"] = ctx.stats
    return rec


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for vid, (name, url) in VENUES.items():
        try:
            rec = probe(vid, name, url)
        except Exception as e:  # keep going for the other venues
            rec = {"venue_id": vid, "error": repr(e)}
        (OUT / f"{vid}.json").write_text(json.dumps(rec, indent=1, default=str))
        print(vid, name, rec.get("status"), len(rec.get("data_files", {})), "data files")


if __name__ == "__main__":
    main()
