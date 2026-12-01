"""Milestone 2: collect -> link to venue -> deduplicate -> resolve field by field.

Tiers (freshness priority): 1 venue website, 2 band website, 3 listing/ticketing site.
Field resolution: per field take the highest tier with a value (ties -> newest fetch),
EXCEPT status: a cancellation/postponement from any source wins. Every source's raw
record is kept in event_source_records.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, time, timedelta

import pandas as pd
from dateutil import parser as dtparse
from rapidfuzz import fuzz, process

from .. import config
from ..fetch import Fetcher
from ..match.normalize import norm_name
from . import artists as artists_mod
from .parsers import DOORS_RX, detect_platforms, jsonld_events
from .platforms import HANDLERS

TIER = {"venue_site": 1, "band_site": 2}
STATUS_RANK = {"cancelled": 4, "postponed": 3, "rescheduled": 2, "moved_online": 1, "scheduled": 0, None: -1}
FIELDS = ["title", "doors_at", "starts_at", "ends_at", "price_min", "price_max", "price_advance", "price_door",
          "is_free", "ticket_url", "age_restriction", "description_excerpt", "room_id"]
HORIZON_DAYS = 21
SKIP_TITLE = re.compile(r"\b(private event|closed for|venue closed|private party|buyout)\b", re.I)
SOLD_RX = re.compile(r"\*?\s*(sold\s*out|low tickets)\s*!?\*?", re.I)


# ------------------------------------------------------------------ time ----
def parse_dt(s, ref_day: date | None = None) -> tuple[datetime | None, bool]:
    """-> (aware datetime in NYC, time_known)."""
    if s is None or (isinstance(s, float) and pd.isna(s)) or str(s).strip() == "":
        return None, False
    s = str(s).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            d = date.fromisoformat(s)
            return datetime.combine(d, time(12), config.TZ), False
        dt = dtparse.parse(s, default=datetime.combine(ref_day or date.today(), time(0)))
    except (ValueError, OverflowError):
        return None, False
    dt = dt.replace(tzinfo=config.TZ) if dt.tzinfo is None else dt.astimezone(config.TZ)
    if not re.search(r"\b(19|20)\d\d\b", s) and dt.date() < (ref_day or date.today()) - timedelta(days=60):
        dt = dt.replace(year=dt.year + 1)  # "Tue, Jan 3" seen in December
    return dt, True


def event_day(dt: datetime, time_known: bool) -> date:
    if not time_known:
        return dt.date()
    return (dt - timedelta(hours=config.EVENT_DAY_START_HOUR)).date()


def time_from_text(t: str | None, day_dt: datetime | None) -> datetime | None:
    if not isinstance(t, str) or not t or day_dt is None:
        return None
    try:
        tt = dtparse.parse(t.replace(".", ""), default=day_dt.replace(tzinfo=None))
    except (ValueError, OverflowError):
        return None
    tt = tt.replace(tzinfo=config.TZ)
    if tt.hour < 6 and day_dt.hour >= 12:  # "doors 11:30pm, show 1am" style rollovers
        tt += timedelta(days=1)
    return tt


# --------------------------------------------------------------- venues -----
class VenueIndex:
    def __init__(self, V: pd.DataFrame, X: pd.DataFrame, RM: pd.DataFrame):
        self.names, self.vids = [], []
        for _, v in V.iterrows():
            for n in [v["name"], *(list(v["aliases"]) if v["aliases"] is not None else [])]:
                nn = norm_name(n)
                if nn:
                    self.names.append(nn); self.vids.append(v["venue_id"])
        self.xw = {(r.source, str(r.source_id)): (r.venue_id, r.room_id) for r in X.itertuples()}
        self.rooms = RM

    def by_source(self, source, sid):
        return self.xw.get((source, str(sid)))

    def by_name(self, name: str | None, min_score=88):
        nn = norm_name(name)
        if not nn or not self.names:
            return None
        hit = process.extractOne(nn, self.names, scorer=fuzz.token_set_ratio)
        if hit and hit[1] >= min_score and len(nn) >= 4:
            return self.vids[hit[2]]
        return None

    def room_for(self, vid, venue_name):
        from ..match.build import split_room
        rn = split_room(venue_name or "")[1]
        if not rn:
            return None
        r = self.rooms[(self.rooms["venue_id"] == vid) & (self.rooms["name"].str.lower() == rn.lower())]
        return r["room_id"].iloc[0] if len(r) else None


# ------------------------------------------------------------ collection ----
def collect_venue_sites(vi: VenueIndex) -> list[dict]:
    S = pd.read_parquet(config.DATA / "venue_sites.parquet") if (config.DATA / "venue_sites.parquet").exists() else pd.DataFrame()
    f = Fetcher("venue_sites", min_interval=3)
    recs, parser_log = [], []
    for _, s in S.iterrows():
        if not isinstance(s.get("events_url"), str):
            parser_log.append({"venue_id": s["venue_id"], "ok": False, "n": 0, "why": "no events page"})
            continue
        p = f.get(s["events_url"], max_age_h=10)
        if not p.ok:
            parser_log.append({"venue_id": s["venue_id"], "ok": False, "n": 0, "why": f"http {p.status}"})
            continue
        evs = jsonld_events(p.body, p.url)
        used = ["jsonld"] if evs else []
        for plat in detect_platforms(p.body):
            if plat in HANDLERS and (not evs or plat in ("squarespace",)):
                got = HANDLERS[plat](f, p.url, p.body)
                if got:
                    evs += got; used.append(plat)
        from . import custom
        if not evs and s["venue_id"] in custom.PARSERS:
            evs = custom.PARSERS[s["venue_id"]](f, p.url, p.body); used.append("custom")
        n_kept = 0
        for e in evs:
            vid = s["venue_id"]
            if e.get("venue_name"):
                other = vi.by_name(e["venue_name"])
                if other is None and fuzz.token_set_ratio(norm_name(e["venue_name"]), norm_name(vi.names[vi.vids.index(vid)] if vid in vi.vids else "")) < 70:
                    continue  # promoter site listing a non-pilot venue
                vid = other or vid
            e.update(source="venue_site", tier=1, venue_id=vid, room_id=vi.room_for(vid, e.get("venue_name")),
                     fetched_at=p.fetched_at, source_url=e.get("source_url") or p.url)
            recs.append(e); n_kept += 1
        parser_log.append({"venue_id": s["venue_id"], "ok": bool(evs), "n": n_kept, "why": ",".join(used) or "no events parsed"})
    pd.DataFrame(parser_log).to_parquet(config.DATA / "parser_log.parquet", index=False)
    from .platforms import VP_ERRORS
    if VP_ERRORS:
        (config.DATA / "platform_errors.json").write_text(json.dumps(VP_ERRORS, indent=1, default=str))
    return recs


def collect_listings(vi: VenueIndex) -> list[dict]:
    p = config.LEADS / "listing_events.parquet"
    if not p.exists():
        return []
    E = pd.read_parquet(p)
    recs = []
    for e in E.to_dict("records"):
        sid = e.get("venue_url") or f"{e['source']}:{(e.get('venue_name') or '').lower()}"
        hit = vi.by_source(e["source"], sid)
        vid, room = hit if hit else (vi.by_name(e.get("venue_name"), 92), None)
        if not vid:
            continue
        for k in ("artists", "venue_address"):
            if isinstance(e.get(k), str):
                try:
                    e[k] = json.loads(e[k])
                except json.JSONDecodeError:
                    pass
        e.update(tier=3, venue_id=vid, room_id=room or vi.room_for(vid, e.get("venue_name")))
        recs.append(e)
    return recs


def collect_band_sites(vi: VenueIndex, events_so_far: pd.DataFrame) -> list[dict]:
    """Tier 2: official artist sites (from MusicBrainz url-rels) for artists playing pilot venues soon."""
    ap = config.DATA / "artists.parquet"
    if not ap.exists() or events_so_far.empty:
        return []
    A = pd.read_parquet(ap)
    A = A[A["website"].notna()].head(150)
    f = Fetcher("band_sites", min_interval=3)
    recs = []
    for _, a in A.iterrows():
        p = f.get(a["website"], max_age_h=24)
        if not p.ok:
            continue
        for e in jsonld_events(p.body, p.url):
            vid = vi.by_name(e.get("venue_name"), 90)
            if vid:
                e.update(source="band_site", tier=2, venue_id=vid, room_id=vi.room_for(vid, e.get("venue_name")),
                         fetched_at=p.fetched_at, artists=e.get("artists") or [a["name"]])
                recs.append(e)
    return recs


def recurring_records() -> list[dict]:
    """User-maintained recurring events (jam sessions, weekly nights) -> concrete dates."""
    p = config.DATA / "recurring_events.csv"
    if not p.exists():
        return []
    R = pd.read_csv(p, dtype=str).fillna("")
    out, today = [], datetime.now(config.TZ).date()
    for r in R.to_dict("records"):
        wd = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].index(r["weekday"][:3].lower())
        for d in range(HORIZON_DAYS):
            day = today + timedelta(days=d)
            if day.weekday() != wd:
                continue
            out.append({"source": "recurring_config", "tier": 1, "parser": "recurring", "venue_id": r["venue_id"],
                        "room_id": r.get("room_id") or None, "title": r["title"],
                        "start": f"{day} {r['start_time']}", "end": f"{day} {r['end_time']}" if r.get("end_time") else None,
                        "price_min": float(r["price"]) if r.get("price") else None,
                        "is_free": r.get("price") in ("0", "0.0"), "source_url": r["source_url"],
                        "fetched_at": datetime.now(config.TZ).isoformat(), "artists": [], "is_recurring": True})
    return out


# ------------------------------------------------------------ normalize -----
def normalize(recs: list[dict]) -> pd.DataFrame:
    rows = []
    now = datetime.now(config.TZ)
    for e in recs:
        e = {k: (None if isinstance(v, float) and v != v else v) for k, v in e.items()}
        title = (e.get("title") or "")
        if SKIP_TITLE.search(title):
            continue
        m = SOLD_RX.search(title)
        if m:
            e["title"] = SOLD_RX.sub("", title).strip(" -:|")
            e.setdefault("availability", "SoldOut")
        st, known = parse_dt(e.get("start"))
        if st is None:
            continue
        en, _ = parse_dt(e.get("end"), st.date())
        doors, _ = parse_dt(e.get("doors"), st.date()) if e.get("doors") else (None, False)
        if doors is None and e.get("doors_text"):
            doors = time_from_text(e["doors_text"], st)
        if en is not None and known and en <= st:
            en = None
        artists = e.get("artists") or []
        if isinstance(artists, str):
            artists = [artists]
        rows.append({
            "source": e.get("source"), "tier": int(e.get("tier", 3)), "parser": e.get("parser"),
            "venue_id": e["venue_id"], "room_id": e.get("room_id"),
            "title": (e.get("title") or "").strip() or None,
            "starts_at": st if known else None, "start_day_only": None if known else st.date(),
            "time_known": known, "event_day": event_day(st, known),
            "doors_at": doors, "ends_at": en, "status": e.get("status"),
            "artists": list(artists),
            "price_min": e.get("price_min"), "price_max": e.get("price_max"),
            "price_advance": e.get("price_advance"), "price_door": e.get("price_door"),
            "is_free": e.get("is_free"), "ticket_url": e.get("ticket_url") or (e.get("event_url") if e.get("source") in ("dice", "eventbrite", "ticketmaster") else None),
            "age_restriction": e.get("age_restriction"), "description_excerpt": e.get("description_excerpt"),
            "source_url": e.get("event_url") or e.get("source_url"), "fetched_at": e.get("fetched_at"),
            "is_recurring": bool(e.get("is_recurring")),
        })
    D = pd.DataFrame(rows)
    if D.empty:
        return D
    lo, hi = (now - timedelta(hours=12)).date(), (now + timedelta(days=HORIZON_DAYS)).date()
    D = D[(D["event_day"] >= lo) & (D["event_day"] <= hi)].reset_index(drop=True)
    D["match_text"] = (D["title"].fillna("") + " " + D["artists"].map(" ".join)).map(norm_name)
    D["record_id"] = [hashlib.sha1(f"{r.source}|{r.source_url}|{r.starts_at or r.start_day_only}|{r.title}".encode()).hexdigest()[:16]
                      for r in D.itertuples()]
    return D.drop_duplicates("record_id").reset_index(drop=True)


# ---------------------------------------------------------------- dedup -----
def same_event(a, b) -> bool:
    ra = a.room_id if isinstance(a.room_id, str) else None
    rb = b.room_id if isinstance(b.room_id, str) else None
    if ra and rb and ra != rb:
        return False
    sim = fuzz.token_set_ratio(a.match_text, b.match_text) if a.match_text and b.match_text else 0
    if a.time_known and b.time_known:
        dt = abs((a.starts_at - b.starts_at).total_seconds()) / 60
        if dt > 90:
            return False
        return sim >= 60 or dt <= 15
    return sim >= 75


def dedupe(D: pd.DataFrame) -> pd.DataFrame:
    D = D.copy()
    D["cluster"] = -1
    cid = 0
    for _, g in D.groupby(["venue_id", "event_day"]):
        rows = list(g.sort_values(["tier", "time_known"], ascending=[True, False]).itertuples())
        reps = []  # (cluster_id, representative row)
        for r in rows:
            hit = next((c for c, rep in reps if same_event(rep, r)), None)
            if hit is None:
                hit = cid; cid += 1; reps.append((hit, r))
            D.at[r.Index, "cluster"] = hit
    return D


def resolve(D: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    out, ea = [], []
    for c, g in D.groupby("cluster"):
        g = g.sort_values(["tier", "fetched_at"], ascending=[True, False])
        ev, fsrc = {}, {}
        for fld in FIELDS:
            cand = g[g[fld].notna()] if fld in g else g.iloc[0:0]
            if fld == "starts_at":
                cand = g[g["time_known"]]
            if len(cand):
                ev[fld] = cand.iloc[0][fld]
                fsrc[fld] = f"{cand.iloc[0]['source']}"
            else:
                ev[fld] = None
        stats_ = [x if isinstance(x, str) else None for x in g["status"]]
        st = max(stats_, key=lambda s: STATUS_RANK.get(s, -1))
        ev["status"] = st or "scheduled"
        fsrc["status"] = g["source"].iloc[stats_.index(st)] if st else "default"
        arts = next((a for a in g.sort_values("tier")["artists"] if len(a)), [])
        if not arts and ev["title"]:
            arts = artists_mod.split_title(ev["title"])
        ev.update(venue_id=g["venue_id"].iloc[0], event_day=g["event_day"].iloc[0],
                  source_url=g.iloc[0]["source_url"], field_sources=json.dumps(fsrc),
                  is_recurring=bool(g["is_recurring"].any()), n_sources=g["source"].nunique(),
                  sources=sorted(g["source"].unique()), time_known=bool(g["time_known"].any()),
                  updated_at=datetime.now(config.TZ))
        key = f"{ev['venue_id']}|{ev['event_day']}|{(ev['starts_at'] or '')}|{norm_name(ev['title'])[:40]}"
        ev["event_id"] = "e_" + hashlib.sha1(key.encode()).hexdigest()[:12]
        D.loc[g.index, "event_id"] = ev["event_id"]
        ev["artists"] = arts
        out.append(ev)
    E = pd.DataFrame(out)
    # safety net: clusters that resolve to the same id are the same show -> keep the better one
    if len(E) and E["event_id"].duplicated().any():
        E = E.sort_values(["n_sources", "time_known"], ascending=False).drop_duplicates("event_id").sort_index()
    return E, D


def mark_recurring(E: pd.DataFrame) -> pd.DataFrame:
    if E.empty:
        return E
    E["title_norm"] = E["title"].map(norm_name)
    E["wd"] = pd.to_datetime(E["event_day"]).dt.weekday
    cnt = E.groupby(["venue_id", "title_norm", "wd"])["event_day"].transform("nunique")
    E["is_recurring"] = E["is_recurring"] | (cnt >= 3)
    return E.drop(columns=["title_norm", "wd"])


# ------------------------------------------------------------------ run -----
def run() -> dict:
    V = pd.read_parquet(config.DATA / "venues.parquet")
    X = pd.read_parquet(config.DATA / "venue_source_ids.parquet")
    RM = pd.read_parquet(config.DATA / "rooms.parquet")
    vi = VenueIndex(V, X, RM)
    recs = collect_venue_sites(vi) + collect_listings(vi) + recurring_records()
    D = normalize(recs)
    D = dedupe(D)
    E, D = resolve(D)
    # artists + MusicBrainz, then tier-2 band sites, then re-resolve with them included
    A, EA = artists_mod.build(E)
    band = collect_band_sites(vi, E)
    if band:
        D2 = normalize(recs + band)
        D2 = dedupe(D2)
        E, D = resolve(D2)
        A, EA = artists_mod.build(E)
    E = mark_recurring(E)
    # persist
    E_out = E.drop(columns=["artists", "sources", "n_sources", "time_known"]).copy()
    for c in ("doors_at", "starts_at", "ends_at"):
        E_out[c] = pd.to_datetime(E_out[c], utc=True)
    E_out.to_parquet(config.DATA / "events.parquet", index=False)
    E[["event_id", "sources", "n_sources", "time_known"]].to_parquet(config.DATA / "event_meta.parquet", index=False)
    SR = D.copy()
    SR["payload"] = SR.apply(lambda r: json.dumps({k: (str(r[k]) if r[k] is not None else None) for k in
        ["title", "starts_at", "start_day_only", "doors_at", "ends_at", "status", "artists", "price_min", "price_max",
         "price_advance", "price_door", "is_free", "ticket_url", "age_restriction", "description_excerpt", "room_id"]},
        default=str), axis=1)
    SR = SR.rename(columns={"tier": "source_tier"})[["record_id", "event_id", "source", "source_tier", "parser",
                                                       "source_url", "fetched_at", "payload"]]
    SR["fetched_at"] = pd.to_datetime(SR["fetched_at"], utc=True, errors="coerce")
    SR.to_parquet(config.DATA / "event_source_records.parquet", index=False)
    A.to_parquet(config.DATA / "artists.parquet", index=False)
    EA.to_parquet(config.DATA / "event_artists.parquet", index=False)
    from .. import db
    db.rebuild()
    comp = {f: round(float(E_out[f].notna().mean()), 3) for f in
            ["starts_at", "doors_at", "ends_at", "price_min", "ticket_url", "age_restriction", "room_id"]} if len(E_out) else {}
    return {"source_records": int(len(D)), "records_by_source": D["source"].value_counts().to_dict() if len(D) else {},
            "events": int(len(E_out)), "venues_with_events": int(E_out["venue_id"].nunique()) if len(E_out) else 0,
            "multi_source_events": int((E["n_sources"] > 1).sum()) if len(E) else 0,
            "cancelled": int((E_out["status"] == "cancelled").sum()) if len(E_out) else 0,
            "recurring": int(E_out["is_recurring"].sum()) if len(E_out) else 0,
            "field_completeness": comp, "artists": int(len(A)),
            "artists_with_mbid": int(A["mbid"].notna().sum()) if len(A) else 0}
