"""Data-quality checks, run every pipeline run -> data/quality.json + docs/quality.md.

Each check counts violations in the *published* tables and lists examples, so fixes can be
measured before/after with the same yardstick. Checks are cheap and rule-based; labeled
vetting accuracy (docs/metrics.md) is the complementary, human-judged measure.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

import pandas as pd
from rapidfuzz import fuzz

from . import config
from .match.normalize import domain, name_key, norm_name

NYC_AREA = {"212", "646", "332", "917", "718", "347", "929"}
TITLE_VENUE_RX = r"(?:\s*[@|–—-]\s*|\s+at\s+){name}\b.*$"
EVENTY = re.compile(r"\b(?:annual|celebration|edition|festival|series|vol\.?\s*\d+|holiday|tribute|showcase|presents?|"
                    r"night\s+series|birthday|release|anniversary)\b", re.I)
STOP_ARTISTS = {"tbd", "tba", "special guest", "special guests", "guests", "more", "and more", "friends", "dj", "djs",
                "live", "live music", "various artists", "lineup tba", "support"}


def _pq(name):
    p = config.DATA / name
    return pd.read_parquet(p) if p.exists() else None


def domain_matches_name(name: str, dom: str) -> bool:
    if not dom:
        return True
    d = re.sub(r"\.(com|net|org|nyc|bar|co|us|info|club|nyc\.com)$", "", dom).replace("-", "").replace(".", "")
    k = name_key(name)
    return bool(k) and (fuzz.partial_ratio(k, d) >= 70 or fuzz.partial_ratio(d, k) >= 70)


def run() -> dict:
    V, E, A = _pq("venues.parquet"), _pq("events.parquet"), _pq("artists.parquet")
    EA, M = _pq("event_artists.parquet"), _pq("event_meta.parquet")
    checks = {}

    def add(key, label, df, cols, step):
        checks[key] = {"label": label, "step": step, "count": int(len(df)),
                       "examples": df[cols].head(6).astype(str).values.tolist() if len(df) else []}

    if V is not None:
        V = V.copy()
        V["ac"] = V["phone"].astype(str).str[2:5]
        add("venue_phone_non_nyc", "Venue phone with a non-NYC area code", V[V["phone"].notna() & ~V["ac"].isin(NYC_AREA)],
            ["name", "phone"], "match")
        V["dom"] = V["website"].map(domain)
        add("venue_website_unrelated", "Review only: venue website on another name's domain (often a parent company)",
            V[[not domain_matches_name(n, d) for n, d in zip(V["name"], V["dom"])]], ["name", "website"], "match")
        add("venue_website_blocked_host", "Venue website on a government / parks / directory host",
            V[V["website"].astype(str).str.contains(r"nycgovparks|\.gov\b|yelp\.|tripadvisor|google\.", regex=True)],
            ["name", "website"], "match")
        add("venue_name_case", "Venue name in ALL CAPS", V[V["name"].str.isupper() & (V["name"].str.len() > 4)], ["name"], "match")
        V["k"] = V["name"].map(name_key)
        add("venue_duplicate_name", "Two venues with the same name key", V[V["k"].duplicated(keep=False)].sort_values("k"),
            ["name", "address"], "match")
        add("venue_no_bin", "Venue without a BIN", V[V["bin"].isna()], ["name", "address"], "geocode")
    if E is not None and V is not None and len(E):
        vn = dict(zip(V["venue_id"], V["name"]))
        E = E.copy()
        E["vname"] = E["venue_id"].map(vn)
        tv = [isinstance(t, str) and bool(re.search(TITLE_VENUE_RX.format(name=re.escape(v)), t, re.I))
              for t, v in zip(E["title"], E["vname"])]
        add("event_title_has_venue", "Event title still carries the venue name ('X @ Venue')", E[tv], ["vname", "title"], "events")
        st = pd.to_datetime(E["starts_at"], utc=True).dt.tz_convert(config.TZ)
        odd = E[st.dt.hour.between(5, 10) & ~E["title"].astype(str).str.contains(r"brunch|morning|breakfast|kids|yoga|run\b", case=False)]
        add("event_start_implausible", "Event starting 5-11 a.m. (likely an a.m./p.m. error)", odd, ["vname", "title"], "events")
        add("event_time_tba", "Event with no start time", E[E["starts_at"].isna()], ["vname", "title"], "events")
        x = E.assign(tn=E["title"].map(norm_name), st=st).dropna(subset=["st"])
        cv = x[x.duplicated(["tn", "st"], keep=False) & (x["tn"].str.len() > 3)]
        add("event_cross_venue_duplicate", "Same title at the same time at two venues", cv.sort_values("tn"), ["vname", "title"], "events")
        add("event_price_outlier", "Price above $300 or min > max",
            E[(E["price_min"] > 300) | (E["price_min"] > E["price_max"])], ["vname", "title", "price_min"], "events")
        add("event_past_shipped", "Event already over but still in the export window",
            E[pd.to_datetime(E["event_day"]) < pd.Timestamp(datetime.now(config.TZ).date()) - pd.Timedelta(days=1)],
            ["vname", "title"], "export")
    if A is not None and len(A):
        add("artist_eventy_name", "Artist name that looks like an event title", A[A["name"].astype(str).str.contains(EVENTY)],
            ["name"], "artists")
        add("artist_stopword", "Placeholder used as an artist (TBD, special guests...)",
            A[A["name"].astype(str).str.lower().str.strip().isin(STOP_ARTISTS)], ["name"], "artists")
        risky = A[A["mbid"].notna() & ((A["name"].astype(str).str.len() <= 4) | A["name"].astype(str).str.contains(EVENTY))]
        add("artist_risky_mbid", "MusicBrainz link on a very short or event-like name", risky, ["name", "mbid"], "artists")
    out = {"checked_at": datetime.now(config.TZ).isoformat(),
           "totals": {"venues": 0 if V is None else len(V), "events": 0 if E is None else len(E), "artists": 0 if A is None else len(A)},
           "checks": checks}
    prev = json.loads((config.DATA / "quality.json").read_text()) if (config.DATA / "quality.json").exists() else None
    (config.DATA / "quality.json").write_text(json.dumps(out, indent=1, default=str))
    lines = ["# Data-quality checks", f"_{out['checked_at'][:16].replace('T', ' ')} ET · venues {out['totals']['venues']} · "
             f"events {out['totals']['events']} · artists {out['totals']['artists']}_", "",
             "| step | check | now | previous run |", "|---|---|---|---|"]
    for k, c in checks.items():
        pc = (prev or {}).get("checks", {}).get(k, {}).get("count", "")
        lines.append(f"| {c['step']} | {c['label']} | {c['count']} | {pc} |")
    lines += ["", "Examples of open issues:", ""]
    for k, c in checks.items():
        if c["count"]:
            lines.append(f"- **{c['label']}**: " + "; ".join(" / ".join(e) for e in c["examples"][:4]))
    (config.ROOT / "docs").mkdir(exist_ok=True)
    (config.ROOT / "docs" / "quality.md").write_text("\n".join(lines) + "\n")
    return {k: c["count"] for k, c in checks.items()}
