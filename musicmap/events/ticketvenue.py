"""Venue from the ticket page, for listings whose venue label is an umbrella (step `ticketvenue`).

DoNYC files every SmallsLIVE show under its "Smalls Jazz Club" venue page, but the SmallsLIVE Foundation runs three
rooms: Smalls (183 W 10th St), Mezzrow (163 W 10th St) and Jazzcultural (349 W 46th St). Each DoNYC listing links to
its smallslive.com/events/<id> page, which says "Live at <room>". This step fetches those pages (robots honoured,
>=2 s per host, honest User-Agent) and writes data/events/corrections/ticket_venue.parquet:

    event_obs_id, source, ticket_url, http_status, venue_on_page, evidence (<=200 chars), fetched_at

Consumers (event dedupe prep, event dedupe venue patch, linking prep) replace the umbrella venue of those observations
with the room named on the page. Add other umbrella labels to UMBRELLAS when they turn up.
"""
from __future__ import annotations

import glob
import re
from datetime import datetime, timezone

import pandas as pd

from . import schema
from .util import EvCtx

OUT_DIR = schema.EV / "corrections"
OUT = OUT_DIR / "ticket_venue.parquet"

# host pattern -> rooms the page may name (canonical name, regex)
UMBRELLAS = {
    r"smallslive\.com/events/\d+": [
        ("Mezzrow", r"\bMezzrow\b"),
        ("Jazzcultural", r"\bJazz\s?cultural\b"),
        ("Smalls Jazz Club", r"\bSmalls\b(?!\s*LIVE)(?!live)"),
    ],
}
LIVE_AT = re.compile(r"Live\s+at\s+(?:the\s+)?([A-Z][\w' ]{2,40})", re.I)


def _text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", html))


def venue_from_page(url: str, html: str) -> tuple[str | None, str]:
    rooms = next((r for pat, r in UMBRELLAS.items() if re.search(pat, url)), None)
    if not rooms:
        return None, ""
    t = _text(html)
    m = LIVE_AT.search(t)
    if m:
        cand = m.group(1)
        for name, rx in rooms:
            if re.search(rx, cand, re.I):
                return name, t[max(0, m.start() - 60): m.end() + 80].strip()[:200]
    # Jazzcultural pages give its street address; every page's footer carries the foundation's 183 W 10th St and the
    # nav links to jazzcultural.com, so neither of those decides
    a = re.search(r"349\s+W(?:est|\.)?\s+46", t, re.I)
    if a and any(n == "Jazzcultural" for n, _ in rooms):
        return "Jazzcultural", t[max(0, a.start() - 80): a.end() + 80].strip()[:200]
    m2 = re.search(r"163\s+W(?:est|\.)?\s+10", t, re.I)
    if m2:
        return "Mezzrow", t[max(0, m2.start() - 80): m2.end() + 80].strip()[:200]
    # fallback: exactly one room named in the page body
    hits = [(name, re.search(rx, t, re.I)) for name, rx in rooms]
    hits = [(n, h) for n, h in hits if h]
    if len(hits) == 1:
        n, h = hits[0]
        return n, t[max(0, h.start() - 80): h.end() + 80].strip()[:200]
    return None, ("ambiguous: " + ", ".join(n for n, _ in hits))[:200]


def targets() -> pd.DataFrame:
    rows = []
    for f in glob.glob(str(schema.OBS / "events" / "*.parquet")):
        d = pd.read_parquet(f, columns=["event_obs_id", "source", "ticket_url", "source_url"])
        for c in ("ticket_url", "source_url"):
            d2 = d[d[c].fillna("").str.contains("|".join(UMBRELLAS))][["event_obs_id", "source", c]]
            rows.append(d2.rename(columns={c: "ticket_url"}))
    t = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["event_obs_id", "source", "ticket_url"])
    return t.drop_duplicates(["event_obs_id", "ticket_url"])


def run(deadline: float) -> dict:
    import time
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t = targets()
    done = pd.read_parquet(OUT) if OUT.exists() else pd.DataFrame(columns=["ticket_url"])
    ok_done = set(done[done.get("venue_on_page").notna()].ticket_url) if len(done) else set()
    ctx = EvCtx(source="ticketvenue", source_type="ticketing", deadline=deadline)
    out = []
    cache: dict[str, tuple] = {}
    for r in t.itertuples(index=False):
        if r.ticket_url in ok_done or time.time() > deadline:
            continue
        if r.ticket_url not in cache:
            if ctx.robots_verdict(r.ticket_url) == "disallowed":
                cache[r.ticket_url] = (None, None, "robots disallow")
            else:
                p = ctx.get(r.ticket_url, raise_blocked=False, interval=2.0, persist=False)
                v, ev = venue_from_page(r.ticket_url, p.body) if p.ok else (None, f"http {p.status}")
                cache[r.ticket_url] = (p.status, v, ev)
        st, v, ev = cache[r.ticket_url]
        out.append(dict(event_obs_id=r.event_obs_id, source=r.source, ticket_url=r.ticket_url, http_status=st,
                        venue_on_page=v, evidence=ev,
                        fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds")))
    new = pd.DataFrame(out)
    allr = pd.concat([done[done.ticket_url.isin(ok_done)] if len(done) else done, new], ignore_index=True)
    allr = allr.drop_duplicates(["event_obs_id", "ticket_url"], keep="last")
    allr.to_parquet(OUT, index=False)
    return {"targets": len(t), "fetched_now": len(cache), "rows": len(allr),
            "by_venue": allr.venue_on_page.fillna("none").value_counts().to_dict(), "robots": ctx.robots}
