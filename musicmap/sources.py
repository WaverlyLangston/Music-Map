"""Master source list: every source of every pipeline in one table, grouped by site, with what is pulled and how
each source performs in each process.

    python -m musicmap.sources       # ~20 s; also runs after every collection summary (venue and event Actions runs)

Inputs (read-only): each collection stage's run table (data/collect/sources.parquet, data/events/sources.parquet —
status, method, robots, counts per run) and the stage outputs. Writes:
  data/sources/master_sources.parquet   one row per source (feed), all metrics
  docs/sources.md                       the readable master list, one section per site

Metric columns (blank = not used by that process):
  venues   v_obs observations · v_venues venues it is part of · v_music music-candidate venues · v_core core venues ·
           v_shown shown display values that cite it
  events   e_obs observations kept · e_events unique events · e_multi share of its events also seen by another source ·
           e_displayable displayable events · e_shown shown display values that cite it · e_mapped events on the map
  performers  p_sightings name–link sightings · p_anchors identity links of confirmed performers · p_shown card links
  linking  l_ids event-site venue ids seen on mapped events · l_certain highly certain · l_conflict umbrella / conflict
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/sources"
DOC = ROOT / "docs/sources.md"

# site (section) for sources whose url doesn't say it; everything else is grouped by its domain
SITE = {
    "osm": "OpenStreetMap", "overpass_api": "OpenStreetMap", "overture": "Overture Maps", "foursquare_os": "Foursquare OS Places",
    "wikidata": "Wikidata", "wikidata_sparql": "Wikidata", "wikipedia": "Wikipedia", "musicbrainz": "MusicBrainz",
    "musicbrainz_api": "MusicBrainz", "venue_sites": "Venue websites", "irs_eo_bmf": "IRS",
    "omr_shows_api": "Oh My Rockness", "ohmyrockness_shows_api": "Oh My Rockness", "ohmyrockness": "Oh My Rockness",
    "resident_advisor_pages": "Resident Advisor", "resident_advisor": "Resident Advisor", "humanitix_events": "Humanitix",
    "bandsintown_rest": "Bandsintown", "bandsintown_api": "Bandsintown", "eventbrite_api": "Eventbrite",
    "eventbrite_search": "Eventbrite", "songkick_api": "Songkick", "jambase_api": "JamBase", "ticketweb_venues": "TicketWeb", "ticketweb_events": "TicketWeb",
    "venue_site": "Venue websites (accepted collectors, docs/venuesites)",
    "timeout_venue_pages": "Time Out", "timeout_ny": "Time Out", "timeout": "Time Out", "dice_browse": "Dice",
    "donyc_sitemap": "DoNYC", "partiful_discover": "Partiful", "posh_explore": "Posh", "wbgo_calendar": "WBGO",
    "brooklynvegan_tags": "BrooklynVegan", "bushwickdaily_events": "Bushwick Daily", "seetickets_eventim": "See Tickets",
    "smalls_mezzrow": "SmallsLIVE", "smallslive": "SmallsLIVE", "gothamist_wnyc": "Gothamist / WNYC",
}
NAMES = {"dice.fm": "Dice", "donyc.com": "DoNYC", "eventbrite.com": "Eventbrite", "eventbriteapi.com": "Eventbrite",
         "ohmyrockness.com": "Oh My Rockness", "ra.co": "Resident Advisor", "songkick.com": "Songkick",
         "ticketmaster.com": "Ticketmaster", "seatgeek.com": "SeatGeek", "bandsintown.com": "Bandsintown",
         "jambase.com": "JamBase", "nycjazzrecord.com": "NYC Jazz Record", "timeout.com": "Time Out",
         "brooklynvegan.com": "BrooklynVegan", "wbgo.org": "WBGO", "ticketweb.com": "TicketWeb",
         "seetickets.us": "See Tickets", "humanitix.com": "Humanitix", "partiful.com": "Partiful", "posh.vip": "Posh",
         "smallslive.com": "SmallsLIVE", "opendate.io": "Opendate", "venuepilot.co": "VenuePilot",
         "venuepilot.com": "VenuePilot", "tixr.com": "Tixr", "shotgun.live": "Shotgun", "axs.com": "AXS",
         "livenation.com": "Live Nation", "musicbrainz.org": "MusicBrainz", "bushwickdaily.com": "Bushwick Daily",
         "gothamist.com": "Gothamist / WNYC", "hothousejazz.com": "Hot House Jazz", "nyc-noise.com": "NYC Noise",
         "allevents.in": "allevents", "universe.com": "Universe", "etix.com": "Etix", "ovationtix.com": "OvationTix",
         "ticketleap.com": "TicketLeap", "tickettailor.com": "Ticket Tailor", "feverup.com": "Fever"}
DOMAIN_SITE = {"data.cityofnewyork.us": "NYC Open Data", "data.ny.gov": "NY State Open Data",
               "nycgovparks.org": "NYC Parks", "nyc.gov": "NYC government web pages"}
# event-site venue id prefixes (linking ledger) -> source
PID_SOURCE = {"dice": "dice", "donyc": "donyc", "ebv": "eventbrite", "omr": "ohmyrockness", "ra": "resident_advisor"}
# performer identity link types -> master rows
LINK_SITE = {"website": ("Performer websites", "performer_websites"), "spotify": ("Spotify", "spotify"),
             "bandcamp": ("Bandcamp", "bandcamp"), "youtube": ("YouTube", "youtube"),
             "apple_music": ("Apple Music", "apple_music"), "soundcloud": ("SoundCloud", "soundcloud"),
             "tidal": ("Tidal", "tidal"), "deezer": ("Deezer", "deezer"), "audiomack": ("Audiomack", "audiomack")}
V_FIELDS = {"with_geocode": "address+pin", "with_bin": "BIN", "with_phone": "phone", "with_website": "website",
            "with_music_evidence": "music evidence"}
E_FIELDS = {"pct_start_time": "start", "pct_doors": "doors", "pct_performers": "performers",
            "pct_performer_ids": "performer links/ids", "pct_venue_id": "venue id", "pct_address": "venue address",
            "pct_ticket_url": "ticket link", "pct_price": "price", "pct_genre": "genre", "pct_description": "description"}


def _n(v) -> int:
    try:
        return 0 if v is None or pd.isna(v) else int(v)
    except (TypeError, ValueError):
        return 0


def _site(source: str, url: str | None) -> str:
    if source in SITE:
        return SITE[source]
    url = (url or "").replace("\\", "")
    host = urlsplit(url if "://" in url else f"https://{url}").netloc.lower().removeprefix("www.").split("/")[0]
    for d, s in DOMAIN_SITE.items():
        if host.endswith(d):
            return s
    host = re.sub(r"^(rest|api|app|web|events|wl|concerts|link|portal|tickets|m)\.", "", host)
    return NAMES.get(host, host or source)


def _q(con, sql: str) -> pd.DataFrame:
    try:
        return con.execute(sql).df()
    except duckdb.Error:
        return pd.DataFrame()


def _counts(df: pd.DataFrame, col: str) -> dict:
    return dict(zip(df.source, df[col])) if len(df) else {}


def build() -> pd.DataFrame:
    con = duckdb.connect()
    r = lambda p: (ROOT / p).as_posix()  # noqa: E731
    # ---- per-stage run tables
    cv = pd.read_parquet(ROOT / "data/collect/sources.parquet") if (ROOT / "data/collect/sources.parquet").exists() else pd.DataFrame(columns=["source"])
    ce = pd.read_parquet(ROOT / "data/events/sources.parquet") if (ROOT / "data/events/sources.parquet").exists() else pd.DataFrame(columns=["source"])
    # ---- venues
    vobs = f"read_parquet('{r('data/collect/observations')}/*.parquet', union_by_name=true)"
    vlinks = _q(con, f"""
        with o as (select obs_id, regexp_replace(source, '__.*$', '') source from {vobs}),
             l as (select obs_id, venue_id from '{r('data/dedupe/links.parquet')}' where role = 'member'),
             v as (select venue_id, music_candidate from '{r('data/dedupe/venues.parquet')}'),
             c as (select venue_id, true core from '{r('data/core/venues.parquet')}')
        select o.source, count(distinct l.venue_id) v_venues,
               count(distinct l.venue_id) filter (where v.music_candidate) v_music,
               count(distinct l.venue_id) filter (where c.core) v_core
        from o join l using (obs_id) join v using (venue_id) left join c using (venue_id) group by 1""")
    vshown = _q(con, f"""select s source, count(*) v_shown from (select unnest(sources) s from
                         '{r('data/display/display_fields.parquet')}' where "show") group by 1""")
    # ---- events
    eobs = f"read_parquet('{r('data/events/observations/events')}/*.parquet', union_by_name=true)"
    ev = _q(con, f"""
        with o as (select event_obs_id, source from {eobs}),
             l as (select event_obs_id, event_id from '{r('data/eventdedupe/links.parquet')}'),
             n as (select event_id, count(distinct source) ns from o join l using (event_obs_id) group by 1),
             d as (select event_id, displayable from '{r('data/eventdisplay/event_display.parquet')}'),
             m as (select event_id, true mapped from '{r('data/linking/event_points.parquet')}')
        select o.source, count(distinct l.event_id) e_events,
               round(avg(case when n.ns > 1 then 1.0 else 0 end), 3) e_multi,
               count(distinct l.event_id) filter (where d.displayable) e_displayable,
               count(distinct l.event_id) filter (where m.mapped) e_mapped
        from o join l using (event_obs_id) join n using (event_id) left join d using (event_id)
        left join m using (event_id) group by 1""")
    eshown = _q(con, f"""select s source, count(*) e_shown from (select unnest(from_json(sources, '["varchar"]')) s
                         from '{r('data/eventdisplay/display_fields.parquet')}' where "show" and sources is not null)
                         group by 1""")
    eo = _q(con, f"select source, count(*) e_obs from {eobs} group by 1")
    # ---- performers
    psight = _q(con, f"""select source, count(*) p_sightings from '{r('data/performers/ledger/link_observations.parquet')}'
                         group by 1""")
    plinks = _q(con, f"select link_type, sources from '{r('data/performers/performer_links.parquet')}' where role = 'anchor'")
    pd_ = _q(con, f"select * from '{r('data/performerdisplay/performer_display.parquet')}' where display_ok")
    # ---- linking: event-site venue ids
    ids = _q(con, f"""select platform, count(*) l_ids, count(*) filter (where status = 'highly_certain') l_certain,
                      count(*) filter (where status = 'conflict') l_conflict
                      from '{r('data/eventdedupe/venue_id_ledger/venue_ids.parquet')}' group by 1""")
    ids["source"] = ids.platform.map(PID_SOURCE) if len(ids) else []

    # ---- one row per source
    rows: dict[str, dict] = {}

    def row(src, **kw):
        d = rows.setdefault(src, {"source": src, "pipelines": set(), "fields": {}})
        for k, v in kw.items():
            if v is not None and not (isinstance(v, float) and pd.isna(v)):
                d[k] = v
        return d

    for x in cv.to_dict("records"):
        d = row(x["source"], url=x.get("url"), source_type=x.get("source_type"), method_venues=x.get("method"),
                status_venues=x.get("status"), robots=x.get("robots"), v_obs=_n(x.get("observations")))
        if d.get("v_obs"):
            d["pipelines"].add("venues")
            d["fields"]["venues"] = ["name"] + [f for c, f in V_FIELDS.items() if _n(x.get(c)) > 0]
    for x in ce.to_dict("records"):
        d = row(x["source"], url=x.get("url") or rows.get(x["source"], {}).get("url"), source_type=x.get("source_type"),
                method_events=x.get("method"), status_events=x.get("status"), key_needed=x.get("key_needed"),
                terms=x.get("terms"))
        if _n(x.get("kept_after_scope")) or _n(x.get("events")):
            d["pipelines"].add("events")
            d["fields"]["events"] = ["name", "date", "venue"] + [f for c, f in E_FIELDS.items() if (x.get(c) or 0) == (x.get(c) or 0) and (x.get(c) or 0) > 0]
    for df in (vlinks, vshown, ev, eshown, eo):          # metrics only for registered sources (not "site_check", …)
        for x in df.to_dict("records"):
            if x["source"] in rows:
                row(x.pop("source"), **x)
    for x in psight.to_dict("records"):
        d = row(x["source"], p_sightings=int(x["p_sightings"]))
        d["pipelines"].add("performers")
        d["fields"]["performers"] = ["performer names", "performer links"]
    for x in ids.to_dict("records") if len(ids) else []:
        d = row(x["source"], l_ids=int(x["l_ids"]), l_certain=int(x["l_certain"]), l_conflict=int(x["l_conflict"]))
        d["pipelines"].add("linking")
        d["fields"]["linking"] = ["venue id"]
    # performer link sites (identity anchors and card links), one row per site, not per performer
    for lt, (site, key) in LINK_SITE.items():
        n_anchor = int((plinks.link_type == lt).sum()) if len(plinks) else 0
        col = f"{lt}_url"
        n_shown = int(pd_[col].notna().sum()) if len(pd_) and col in pd_ else 0
        if n_anchor or n_shown:
            d = row(key, site=site, url=None, source_type="performer link", p_anchors=n_anchor, p_shown=n_shown)
            d["pipelines"].add("performers")
            d["fields"]["performers"] = ["identity link", "name styling", "bio pointer"] if lt == "website" else \
                ["identity link", "name styling", "platform id"]
    # MusicBrainz is also a performer cross-check (url relations, name collisions)
    if "musicbrainz" in rows:
        rows["musicbrainz"]["pipelines"].add("performers")
        rows["musicbrainz"]["fields"]["performers"] = ["name collisions", "url relations"]
    from .performers.common import FAMILY

    out = []
    for src, d in rows.items():
        d["site"] = d.get("site") or _site(src, d.get("url"))
        d["family"] = FAMILY.get(src)
        if not d["pipelines"]:
            d["pipelines"] = {p for p, k in (("venues", "status_venues"), ("events", "status_events")) if d.get(k)}
            d["used"] = False
        else:
            d["used"] = True
        d["pipelines"] = ",".join(sorted(d["pipelines"]))
        d["fields"] = json.dumps(d["fields"])
        out.append(d)
    M = pd.DataFrame(out)
    num = ["v_obs", "v_venues", "v_music", "v_core", "v_shown", "e_obs", "e_events", "e_displayable", "e_shown",
           "e_mapped", "p_sightings", "p_anchors", "p_shown", "l_ids", "l_certain", "l_conflict"]
    for c in num + ["e_multi"]:
        if c not in M:
            M[c] = None
    for c in num:
        M[c] = M[c].astype("Int64")
    lead = ["site", "source", "used", "pipelines", "source_type", "url", "fields", "status_venues", "status_events",
            "method_venues", "method_events", "robots", "key_needed", "terms", "family"]
    M = M[[c for c in lead if c in M] + [c for c in M if c not in lead]]
    M = M.sort_values(["site", "source"], key=lambda s: s.str.lower()).reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    M.to_parquet(OUT / "master_sources.parquet", index=False)
    write_md(M)
    print(f"master sources: {len(M)} sources, {M.site.nunique()} sites, {int(M.used.sum())} used")
    return M


def _f(v, pct=False):
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA:
        return ""
    return f"{v:.0%}" if pct else f"{int(v):,}"


def write_md(M: pd.DataFrame) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    used = M[M.used]
    L = ["# Master source list", "",
         f"_Generated {now} by `python -m musicmap.sources` from each stage's run table and outputs; "
         "data: `data/sources/master_sources.parquet`. Edit sources in code (collectors), not here._", "",
         f"**{int(M.used.sum())} sources in use** on {used.site.nunique()} sites; {int((~M.used).sum())} more were tried "
         "and are blocked, skipped, empty or waiting for a key (last section). Performer identity links are counted per "
         "site (performer websites, Spotify, …), not per performer; the links themselves live in the performer datasets.", "",
         "Columns per process — **Venues:** obs = observations · venues = venues it is part of (music candidates / core) "
         "· shown = display values that cite it. **Events:** obs = observations kept · events = unique events "
         "(share also seen elsewhere) · displayable · on map · shown = display values that cite it. **Performers:** "
         "sightings = name–link sightings · anchors = identity links of confirmed performers · cards = links shown. "
         "**Linking:** event-site venue ids seen on mapped events (highly certain / conflict).", "",
         "| Site | Source | Used in | Fields pulled | Venues: obs · venues (music/core) · shown | Events: obs · events (multi) · displayable · map · shown | Performers | Linking ids |",
         "|---|---|---|---|---|---|---|---|"]
    for x in used.itertuples(index=False):
        flds = json.loads(x.fields)
        fl = "; ".join(f"{k[0].upper()}: {', '.join(v)}" for k, v in flds.items())
        ven = (f"{_f(x.v_obs)} · {_f(x.v_venues)} ({_f(x.v_music)}/{_f(x.v_core)}) · {_f(x.v_shown)}"
               if "venues" in x.pipelines else "")
        evs = (f"{_f(x.e_obs)} · {_f(x.e_events)} ({_f(x.e_multi, True)}) · {_f(x.e_displayable)} · {_f(x.e_mapped)} · "
               f"{_f(x.e_shown)}" if "events" in x.pipelines else "")
        prf = " · ".join(s for s in (f"{_f(x.p_sightings)} sightings" if pd.notna(x.p_sightings) else "",
                                     f"{_f(x.p_anchors)} anchors" if pd.notna(x.p_anchors) else "",
                                     f"{_f(x.p_shown)} cards" if pd.notna(x.p_shown) else "") if s)
        lnk = f"{_f(x.l_ids)} ({_f(x.l_certain)}/{_f(x.l_conflict)})" if pd.notna(x.l_ids) else ""
        L.append(f"| {x.site} | `{x.source}` | {x.pipelines} | {fl} | {ven} | {evs} | {prf} | {lnk} |")
    rest = M[~M.used]
    L += ["", "## Tried, not contributing", "", "| Site | Source | Pipeline | Status | Note |", "|---|---|---|---|---|"]
    for x in rest.itertuples(index=False):
        st = " / ".join(s for s in (getattr(x, "status_venues", None), getattr(x, "status_events", None))
                        if isinstance(s, str))
        note = next((v for v in (getattr(x, "key_needed", None), getattr(x, "terms", None)) if isinstance(v, str) and v), "")
        L.append(f"| {x.site} | `{x.source}` | {x.pipelines} | {st} | {str(note)[:90]} |")
    DOC.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    build()
