"""Stage 1 — venue source registry, seeded from data we already hold (no fetching).

One row per venue x URL: data/venuesites/registry.parquet (+ .csv).
Seeds (all music candidates):
  * venue display website (shown value)                      -> venue_website
  * venue-crawl calendar / iCal links and ticketing links    -> venue_calendar / third_party_listing
  * event-source venue ids in the ledger (DoNYC, Dice, RA, OMR, Eventbrite) -> third_party_listing (listing pages)
  * venue websites that event sources print (Songkick)       -> venue_website (low confidence)
  * ticket links on events linked to the venue               -> third_party_listing (platform, example URL)
Fetch-based discovery (calendar page, embeds, platform) only for ranked venues: `discover` rows from Actions
(data/venuesites/discovery/*.parquet) are merged in with evidence from the page itself.
Waverly's overrides in data/curated/venue_sources.csv always win (add / reject / set_status / set_role).

  python -m musicmap.venuesite.registry
"""
from __future__ import annotations

import glob
import json
import re
from datetime import date

import numpy as np
import pandas as pd

from . import platforms as PF
from .settings import CURATED, DATA, ROOT

COLS = ["venue_id", "venue_name", "name_flag", "url", "url_role", "platform", "confidence", "evidence", "seed",
        "first_seen", "last_checked", "status"]
TODAY = date.today().isoformat()
LEDGER_CONF = {"highly_certain": 0.95, "very_likely": 0.85, "probable": 0.7, "single": 0.5}
CURATED_COLS = ["id", "action", "venue_id", "url", "url_role", "platform", "value", "reason", "evidence", "decided",
                "by"]


def _p(path, **kw):
    return pd.read_parquet(ROOT / path, **kw)


def venue_names() -> pd.DataFrame:
    """venue_id -> (name, flag). Shown display name if it passes; else the dedupe's most-affiliated name, flagged."""
    D = _p("data/display/venue_display.parquet", columns=["venue_id", "name", "website", "website_confidence",
                                                          "status", "possibly_closed"])
    V = _p("data/dedupe/venues.parquet", columns=["venue_id", "name", "music_candidate", "music_evidence_n",
                                                  "calendar_url", "ical_url", "ticketing", "website", "status",
                                                  "entity_kind", "n_sources"])
    V = V.rename(columns={"name": "dd_name", "website": "dd_website", "status": "dd_status"})
    M = V.merge(D, on="venue_id", how="left")
    M["venue_name"] = M["name"].where(M["name"].notna(), M["dd_name"])
    M["name_flag"] = np.where(M["name"].notna(), "shown", "best_affiliated")
    return M


def _ticketing(raw) -> list[dict]:
    """The dedupe stores ticketing as JSON (a dict, a list, or several dicts, sometimes cut off): read what parses."""
    if not isinstance(raw, str) or not raw.strip():
        return []
    try:
        v = json.loads(raw)
        v = v if isinstance(v, list) else [v]
        out = [json.loads(x) if isinstance(x, str) else x for x in v]
        return [x for x in out if isinstance(x, dict) and x.get("url")]
    except ValueError:
        out = []
        for m in re.finditer(r'"platform":\s*"([^"]*)",\s*"account_or_venue_id":\s*(null|"[^"]*"),\s*"url":\s*"([^"]+)"',
                             raw):
            out.append({"platform": m.group(1), "account_or_venue_id": None if m.group(2) == "null" else m.group(2)[1:-1],
                        "url": m.group(3)})
        return out


def _row(vid, vname, flag, url, role, conf, evidence, seed, platform=None, status="unchecked"):
    return dict(venue_id=vid, venue_name=vname, name_flag=flag, url=url, url_role=role,
                platform=platform or PF.platform_of_url(url), confidence=round(float(conf), 3), evidence=evidence,
                seed=seed, first_seen=TODAY, last_checked=None, status=status)


def seed_rows(M: pd.DataFrame) -> list[dict]:
    rows: list[dict] = []
    music = M[M.music_candidate.fillna(False) & ~M.dd_status.isin(["merged"])]
    nm = dict(zip(M.venue_id, zip(M.venue_name, M.name_flag)))
    for r in music.itertuples(index=False):
        if isinstance(r.website, str) and r.website:
            rows.append(_row(r.venue_id, r.venue_name, r.name_flag, r.website, "venue_website",
                             r.website_confidence if pd.notna(r.website_confidence) else 0.6,
                             "venue display website (shown)", "venue_display"))
        elif isinstance(r.dd_website, str) and r.dd_website:
            rows.append(_row(r.venue_id, r.venue_name, r.name_flag, r.dd_website, "venue_website", 0.4,
                             "venue dedupe website (not shown by display)", "venue_dedupe"))
        site_host = PF.host(r.website if isinstance(r.website, str) else r.dd_website)
        if isinstance(r.calendar_url, str) and r.calendar_url:
            plat = PF.platform_of_url(r.calendar_url)
            own = PF.host(r.calendar_url) == site_host
            role = "venue_calendar" if (own or plat is None) else "third_party_listing"
            rows.append(_row(r.venue_id, r.venue_name, r.name_flag, r.calendar_url, role, 0.75 if own else 0.6,
                             "calendar link found on venue site (venue crawl)", "venue_crawl"))
        if isinstance(r.ical_url, str) and r.ical_url:
            rows.append(_row(r.venue_id, r.venue_name, r.name_flag, r.ical_url, "venue_calendar", 0.75,
                             "iCal link found on venue site (venue crawl)", "venue_crawl", platform="ical"))
        for t in _ticketing(r.ticketing):
            if t.get("platform") in ("resy", "opentable", "tock"):
                continue
            venue_level = bool(t.get("account_or_venue_id"))
            rows.append(_row(r.venue_id, r.venue_name, r.name_flag, t["url"], "third_party_listing",
                             0.8 if venue_level else 0.5,
                             "linked from venue site (venue crawl)" + ("" if venue_level else "; event page only"),
                             "venue_crawl", platform=t.get("platform")))

    # event-source venue ids (ledger): listing pages for the venue on DoNYC / Dice / RA / OMR / Eventbrite
    L = _p("data/eventdedupe/venue_id_ledger/venue_ids.parquet")
    L = L[L.venue_id.notna() & (L.status != "conflict")]
    vo = pd.concat([pd.read_parquet(p, columns=["source", "source_venue_id", "venue_url_on_source", "website",
                                                "name_raw"])
                    for p in glob.glob(str(ROOT / "data/events/observations/venues/*.parquet"))])
    urlmap = {}
    for r in vo.dropna(subset=["venue_url_on_source"]).itertuples(index=False):
        pid = None
        if r.source == "donyc" and isinstance(r.source_venue_id, str):
            pid = "donyc:" + r.source_venue_id
        elif r.source == "resident_advisor" and isinstance(r.source_venue_id, str):
            pid = "ra:" + r.source_venue_id
        elif "dice.fm/venue/" in r.venue_url_on_source:
            pid = "dice:" + r.venue_url_on_source.rstrip("/").rsplit("/", 1)[-1]
        if pid:
            urlmap.setdefault(pid, r.venue_url_on_source)
    for r in L.itertuples(index=False):
        plat, _, sid = r.pid.partition(":")
        url = urlmap.get(r.pid) or {
            "dice": f"https://dice.fm/venue/{sid}", "ra": f"https://ra.co/clubs/{sid}",
            "omr": f"https://www.ohmyrockness.com/venues/{sid}", "donyc": f"https://donyc.com/venues/{sid}",
            "ebv": f"eventbrite-venue:{sid}"}.get(plat)
        if not url:
            continue
        name, flag = nm.get(r.venue_id, (r.top_name, "best_affiliated"))
        rows.append(_row(r.venue_id, name, flag, url, "third_party_listing", LEDGER_CONF.get(r.status, 0.5),
                         f"event-source venue id {r.pid} (ledger {r.status}, {int(r.n_events or 0)} events)",
                         "venue_id_ledger", platform={"ebv": "eventbrite", "omr": "ohmyrockness",
                                                      "ra": "resident_advisor"}.get(plat, plat)))

    # ticket links on events linked to the venue (map points + core events)
    pts = _p("data/linking/event_points.parquet", columns=["event_id", "venue_id", "ticket_url", "info_url",
                                                         "venue_website"])
    T = _p("data/eventdedupe/events.parquet", columns=["event_id", "ticket_urls"])
    T = pts[["event_id", "venue_id"]].merge(T, on="event_id")
    agg: dict = {}
    for r in T.itertuples(index=False):
        try:
            urls = json.loads(r.ticket_urls) if isinstance(r.ticket_urls, str) else list(r.ticket_urls or [])
        except ValueError:
            urls = []
        for u in urls:
            p = PF.platform_of_url(u)
            if p and p in PF.TICKETING:
                a = agg.setdefault((r.venue_id, p), {"n": 0, "ex": u})
                a["n"] += 1
    nev = pts.groupby("venue_id").size().to_dict()
    for (vid, p), a in agg.items():
        name, flag = nm.get(vid, (None, "best_affiliated"))
        share = a["n"] / max(nev.get(vid, 1), 1)
        rows.append(_row(vid, name, flag, a["ex"], "third_party_listing", min(0.4 + 0.4 * share, 0.8),
                         f"ticket link on {a['n']} of {nev.get(vid, 0)} linked December events (example URL)",
                         "event_ticket_links", platform=p))
    # venue websites printed by event sources (Songkick) for linked venues
    return rows


def apply_curated(R: pd.DataFrame) -> pd.DataFrame:
    if not CURATED.exists():
        pd.DataFrame(columns=CURATED_COLS).to_csv(CURATED, index=False)
        return R
    C = pd.read_csv(CURATED, dtype=str).fillna("")
    for c in C.itertuples(index=False):
        m = (R.venue_id == c.venue_id) & ((R.url == c.url) if c.url else True)
        if c.action == "add":
            R = pd.concat([R, pd.DataFrame([_row(c.venue_id, None, "shown", c.url, c.url_role or "venue_calendar",
                                                 1.0, f"curated {c.id}: {c.evidence}", "curated",
                                                 platform=c.platform or None, status="ok")])], ignore_index=True)
        elif c.action == "reject":
            R = R[~m]
        elif c.action == "set_status":
            R.loc[m, "status"] = c.value
            R.loc[m, "evidence"] = R.loc[m, "evidence"] + f"; curated {c.id}"
        elif c.action == "set_role":
            R.loc[m, "url_role"] = c.value
            R.loc[m, "evidence"] = R.loc[m, "evidence"] + f"; curated {c.id}"
    return R


def merge_discovery(R: pd.DataFrame) -> pd.DataFrame:
    files = sorted(glob.glob(str(DATA / "discovery/*.parquet")))
    if not files:
        return R
    D = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    D = D.sort_values("last_checked").drop_duplicates(["venue_id", "url"], keep="last")
    D["seed"] = "discovery"
    key = set(zip(D.venue_id, D.url))
    keep = R[[k not in key for k in zip(R.venue_id, R.url)]]
    old_first = dict(zip(zip(R.venue_id, R.url), R.first_seen))
    D["first_seen"] = [old_first.get(k, f) for k, f in zip(zip(D.venue_id, D.url), D.first_seen)]
    return pd.concat([keep, D[[c for c in COLS if c in D.columns]]], ignore_index=True)


def merge_second_sources(R: pd.DataFrame) -> pd.DataFrame:
    """Second sources of custom-collected (tier 4) venues: the same events in another format or on another site.
    Agreement between the two collectors is their ongoing accuracy check (round 2 decision, 2026-12-10)."""
    fn = DATA / "second_sources.csv"
    if not fn.exists():
        return R
    S = pd.read_csv(fn, dtype=str).fillna("")
    if "second_source" not in R.columns:
        R["second_source"] = None
    for s in S.itertuples(index=False):
        m = (R.venue_id == s.venue_id) & (R.url == s.url)
        ev = f"second source ({s.format}); {s.collector_status}; {s.note}"
        if m.any():
            R.loc[m, "second_source"] = s.collector_status
            R.loc[m, "evidence"] = R.loc[m, "evidence"].fillna("") + "; " + ev
        else:
            R = pd.concat([R, pd.DataFrame([{**_row(s.venue_id, s.venue_name, "shown", s.url, s.url_role, 0.9, ev,
                                                    "second_source", platform=s.platform or None, status="unchecked"),
                                             "second_source": s.collector_status}])], ignore_index=True)
    return R


def build() -> pd.DataFrame:
    M = venue_names()
    R = pd.DataFrame(seed_rows(M), columns=COLS)
    R = R.sort_values("confidence", ascending=False).drop_duplicates(["venue_id", "url"])
    old = DATA / "registry.parquet"
    if old.exists():
        O = pd.read_parquet(old)
        fs = dict(zip(zip(O.venue_id, O.url), O.first_seen))
        R["first_seen"] = [fs.get(k, f) for k, f in zip(zip(R.venue_id, R.url), R.first_seen)]
    R = merge_discovery(R)
    names = dict(zip(M.venue_id, zip(M.venue_name, M.name_flag)))
    R["venue_name"] = [names.get(v, (n, f))[0] for v, n, f in zip(R.venue_id, R.venue_name, R.name_flag)]
    R["name_flag"] = [names.get(v, (n, f))[1] for v, n, f in zip(R.venue_id, R.venue_name, R.name_flag)]
    R = merge_second_sources(R)
    R = apply_curated(R)
    R = R.sort_values(["venue_id", "url_role", "confidence"], ascending=[True, True, False]).reset_index(drop=True)
    R.to_parquet(DATA / "registry.parquet", index=False)
    R.to_csv(DATA / "registry.csv", index=False)
    print(f"registry: {len(R):,} rows, {R.venue_id.nunique():,} venues")
    print(R.groupby(["seed", "url_role"]).size().to_string())
    return R


if __name__ == "__main__":
    build()
