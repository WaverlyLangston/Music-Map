"""Stage 0-1: load the event collection read-only, normalise, write work tables.

Outputs (data/eventdedupe/work/, gitignored):
  obs.parquet   one row per event observation with normalised features
  perf.parquet  one row per performer mention (after splitting 'feat.' tails)
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import duckdb
import pandas as pd

from ..eventdisplay import linkinfo as LI
from . import norm as N

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "data/events/observations"
OUT = ROOT / "data/eventdedupe"
WORK = OUT / "work"


ADDON_RX = re.compile(r"\b(add[- ]?on|merch bundle|treat box at|parking pass|vip upgrade|soundcheck|meet (and|&) greet|"
                      r"fast lane|coat check|bottle service|table reservation|upgrade only|pre-?show dinner package)\b", re.I)
PLACE_GENERIC = {"music", "jazz", "live", "dj", "djs", "party", "xmas", "christmas", "holiday", "holidays", "nye", "new",
                 "years", "year", "eve", "open", "mic", "jam", "session", "sessions", "brunch", "studio", "band",
                 "bands", "blues", "salsa", "dance", "dancing", "happy", "hour", "late", "weekly", "monday", "tuesday",
                 "wednesday", "thursday", "friday", "saturday", "sunday", "mondays", "tuesdays", "wednesdays",
                 "thursdays", "fridays", "saturdays", "sundays", "event", "events", "special", "evening", "spectacular",
                 "entertainment", "nights", "club", "bar", "lounge", "rooftop", "fun", "vibes", "edition"}


TICKET_ROOM: dict = {}


def jl(s):
    if not isinstance(s, str) or not s:
        return None
    try:
        return json.loads(s)
    except ValueError:
        return None


def load():
    con = duckdb.connect()
    ev = con.sql(f"select * from read_parquet('{EV}/events/*.parquet', union_by_name=true)").df()
    pf = con.sql(f"select * from read_parquet('{EV}/performers/*.parquet', union_by_name=true)").df()
    vn = con.sql(f"select * from read_parquet('{EV}/venues/*.parquet', union_by_name=true)").df()
    # LS3: a listing whose own page is gone is no support for a show; live and unchecked ones are
    from ..eventdisplay.linkstate import dead_listings
    dead = dead_listings()
    gone = ev.event_obs_id.isin(dead)
    if gone.any():
        ev.loc[gone, ["event_obs_id", "source", "date", "title", "source_url", "ticket_url"]].to_csv(OUT / "dead_listings.csv", index=False)
        print("dead listings left out of matching:", int(gone.sum()), ev.source[gone].value_counts().head(8).to_dict())
        ev = ev[~gone]
        pf, vn = pf[pf.event_obs_id.isin(set(ev.event_obs_id))], vn[vn.event_obs_id.isin(set(ev.event_obs_id))]
    return ev, pf, vn


def night_of(date: str, m: int | None) -> tuple[str, int | None]:
    """After-midnight sets (00:00-05:00) belong to the previous evening; minutes then run past 1440."""
    if m is None or m >= 300:
        return date, m
    d = dt.date.fromisoformat(date) - dt.timedelta(days=1)
    return d.isoformat(), m + 1440


def perf_rows(pf: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in pf.itertuples(index=False):
        parts = N.split_feat(r.name_raw)
        for j, part in enumerate(parts):
            n = N.norm_perf(part)
            if not n or len(n) < 2:
                continue
            links = []
            cu = N.canon_url(r.performer_url_on_source)
            if cu:
                links.append("purl:" + cu)
            if isinstance(r.source_performer_id, str) and r.source_performer_id:
                links.append(f"pid:{r.source}:{r.source_performer_id}")
            sk = N.site_key(r.website) if isinstance(r.website, str) else None
            if sk:
                links.append("web:" + sk)
            soc = jl(r.socials) or []
            for u in soc if isinstance(soc, list) else []:
                if not isinstance(u, str):
                    continue
                k = N.social_keys(json.dumps([u]))
                if k:
                    links += ["soc:" + x for x in k]
                else:
                    c = N.canon_url(u)
                    h = N.host_of(u) or ""
                    if c and any(x in h for x in ("bandcamp.com", "soundcloud.com", "spotify.com", "youtube.com",
                                                  "music.apple.com", "linktr.ee")) and "/" in c and not N.url_is_generic(c):
                        links.append("plink:" + c)
                    elif c and h and not N.site_key(u) is None:
                        links.append("web:" + N.site_key(u))
            if isinstance(r.musicbrainz_id, str) and r.musicbrainz_id:
                links.append("mbid:" + r.musicbrainz_id.lower())
            ext = jl(r.external_ids)
            if isinstance(ext, dict):
                for k, v in ext.items():
                    if v:
                        links += [f"ext:{k}:{v}"] if k != "instrument" else []     # two guitarists on one bill are two people
            if j > 0:            # featured name split from the tail: platform links belong to the whole billing
                links = []
            rows.append(dict(perf_obs_id=r.perf_obs_id + (f"#{j}" if j else ""), event_obs_id=r.event_obs_id,
                             source=r.source, name_raw=part if j else r.name_raw, name_n=n, name_core=N.perf_core(n),
                             billing_order=r.billing_order, role=("featured" if j else r.role),
                             role_basis=("feat_split" if j else r.role_basis), name_basis=r.name_basis,
                             ocr=(r.name_basis == "image_ocr"),
                             links=sorted(set(links))))
    return pd.DataFrame(rows)


def build():
    global TICKET_ROOM
    from ..events.corrections import ticket_venue_map
    TICKET_ROOM = ticket_venue_map()
    WORK.mkdir(parents=True, exist_ok=True)
    ev, pf, vn = load()
    vn = vn.drop_duplicates("event_obs_id").set_index("event_obs_id")
    perf = perf_rows(pf)
    perf.to_parquet(WORK / "perf.parquet", index=False)
    # flyer-OCR performer candidates are low-trust: kept as values with provenance, never used for matching
    pg = perf[~perf.ocr].sort_values(["event_obs_id", "billing_order"]).groupby("event_obs_id")

    p_names = pg["name_n"].apply(list).to_dict()
    p_cores = pg["name_core"].apply(list).to_dict()
    head = {}
    for eid, g in pg:
        h = g[g.role == "headliner"]
        head[eid] = (h.iloc[0] if len(h) else g.iloc[0]).name_n

    rows = []
    for r in ev.itertuples(index=False):
        v = vn.loc[r.event_obs_id] if r.event_obs_id in vn.index else None
        ex = jl(r.extras) or {}
        date = r.date
        sm, dm = N.minutes(r.start_local), N.minutes(r.doors_local)
        # an exact 00:00 start is a date-only placeholder on JamBase/allevents-style feeds, not a midnight set
        if sm == 0 and r.source not in ("songkick", "resident_advisor", "dice", "donyc"):
            sm = None
        night, sm2 = night_of(date, sm if sm is not None else dm)
        if sm is None:
            sm2 = None
        if dm is not None and night != date and dm < 300:
            dm += 1440
        # Club Free Time 'Z' times: alternative reading = the raw clock as local time
        alt = None
        if r.source == "clubfreetime" and isinstance(ex.get("start_raw"), str):
            alt = N.minutes(ex["start_raw"])
        sets = []
        if r.source == "nycjazzrecord" and ex.get("same_line_sets") in (1, "1"):
            sets = N.parse_times_text(ex.get("times_text"))
        # venue (an umbrella label such as DoNYC's "Smalls Jazz Club" for every SmallsLIVE room is replaced by the
        # room its ticket page names; the umbrella's ids, URL, BIN and website are then not this event's)
        vname = v.name_raw if v is not None else None
        if v is not None and r.event_obs_id in TICKET_ROOM and N.norm_venue(TICKET_ROOM[r.event_obs_id])[0] \
                != N.norm_venue(vname)[0]:
            vname, v = TICKET_ROOM[r.event_obs_id], None
        vn_n, room = N.norm_venue(vname)
        if v is not None and isinstance(v.room_raw, str) and v.room_raw:
            room = v.room_raw
        vkeys = []
        if vn_n:
            vkeys.append("vn:" + vn_n)
        if v is not None:
            svid = v.source_venue_id if isinstance(v.source_venue_id, str) and v.source_venue_id else None
            pref = {"donyc": "donyc", "ohmyrockness": "omr", "resident_advisor": "ra", "eventbrite": "ebv",
                    "eventbrite_api": "ebv", "brooklynpaper_events": "tecv", "amny_events": "tecv"}.get(r.source)
            if svid and pref:
                vkeys.append(f"{pref}:{svid.lower()}")
            vu = v.venue_url_on_source if isinstance(v.venue_url_on_source, str) else None
            if vu:
                cu = N.canon_url(vu)
                if cu and "dice.fm/venue/" in cu:
                    slug = cu.split("dice.fm/venue/")[1]
                    vkeys.append("dicev:" + slug)
                    vkeys.append("dicev:" + slug.rsplit("-", 1)[0])  # drop the random suffix to join room pages
                elif cu and not N.url_is_generic(cu):
                    vkeys.append("vurl:" + cu)
            sk = N.site_key(v.website) if isinstance(v.website, str) else None
            if sk:
                vkeys.append("web:" + sk)
            vkeys += ["soc:" + s for s in N.social_keys(v.socials)]
        bin_ = None
        if v is not None and isinstance(v.bin, str) and v.bin and not v.bin.endswith("000000") and v.bin not in (
                "1000000", "2000000", "3000000", "4000000", "5000000"):
            bin_ = v.bin
        # event links
        links = []
        for u in (r.source_url, r.ticket_url):
            links += N.platform_keys(u)
            cu = N.canon_url(LI.rewrite_link(N.unwrap(u)) if isinstance(u, str) else u)
            if cu and not N.url_is_generic(cu) and not cu.endswith(".pdf"):
                links.append("u:" + cu)
        if isinstance(r.ticket_platform_event_id, str) and r.ticket_platform_event_id and isinstance(r.ticket_platform, str):
            p = {"eventbrite": "eb", "resident_advisor": "ra", "dice": "dicex"}.get(r.ticket_platform)
            if p:
                links.append(f"{p}:{r.ticket_platform_event_id.lower()}")
        links = sorted(set(links))
        title_n = N.norm_title(r.title)
        main, _, tour = title_n.partition(":")
        # listing boilerplate: Songkick "act @ venue", allevents "X Tickets", "at <venue>" tails, years
        raw_t = r.title if isinstance(r.title, str) else ""
        if "@" in raw_t and r.source in ("songkick", "jambase"):
            main = N.norm_title(raw_t.split("@")[0])
        if r.source == "jambase" and " - " in raw_t:
            main = N.norm_title(raw_t.split(" - ")[0])
        main = re.sub(r"\b(tickets?|20(26|27))\b", " ", main)
        vn0, _ = N.norm_venue(v.name_raw if v is not None else None)
        if vn0 and main.endswith(" at " + vn0):
            main = main[: -len(" at " + vn0)]
        main = re.sub(r"\s+", " ", main).strip()
        pn = p_names.get(r.event_obs_id, [])
        # kind of observation
        multi_day = False
        if isinstance(r.end_local, str) and len(r.end_local) >= 10:
            try:
                ed = dt.date.fromisoformat(r.end_local[:10])
                d0 = dt.date.fromisoformat(date)
                em = N.minutes(r.end_local) or 0
                multi_day = (ed - d0).days >= 2 or ((ed - d0).days == 1 and em >= 10 * 60)
            except ValueError:
                pass
        fest = bool(N.FEST_RX.search(r.title if isinstance(r.title, str) else "")) or multi_day
        vt = set(vn_n.split()) if vn_n else set()
        rest = [w for w in N.title_tokens(title_n) if w not in vt]
        latin = isinstance(r.title, str) and not any(ord(c) > 0x24F and c.isalpha() for c in r.title)
        place = (not pn) and latin and all(w in PLACE_GENERIC for w in rest)
        addon = bool(ADDON_RX.search(raw_t))
        kind = "addon" if addon else ("festival" if fest else ("placeholder" if place else "performance"))
        me = jl(r.music_evidence) or []
        rows.append(dict(
            obs_id=r.event_obs_id, source=r.source, source_type=r.source_type, sid=str(r.source_event_id),
            run_id=r.run_id, fetched_at=str(r.fetched_at), source_url=r.source_url, ticket_url=r.ticket_url,
            ticket_platform=r.ticket_platform if isinstance(r.ticket_platform, str) else None,
            title=r.title, subtitle=r.subtitle, title_n=title_n, title_main=main.strip(), title_tour=tour.strip(),
            title_toks=N.title_tokens(title_n),
            date=date, night=night, start_local=r.start_local if isinstance(r.start_local, str) else None,
            doors_local=r.doors_local if isinstance(r.doors_local, str) else None,
            end_local=r.end_local if isinstance(r.end_local, str) else None,
            start_m=sm2, doors_m=dm, alt_m=alt, set_times=sets, has_clock=sm is not None or dm is not None,
            after_midnight=(sm is not None and sm < 300), multi_day=multi_day,
            venue_name=vname, vname_n=vn_n, room=room, venue_keys=sorted(set(vkeys)), bin=bin_,
            borough=(v.borough if v is not None and isinstance(v.borough, str) else r.borough),
            perf_n=pn, perf_core=p_cores.get(r.event_obs_id, []), headliner=head.get(r.event_obs_id),
            n_perf=len(pn), links=links,
            price_min=r.price_min, price_max=r.price_max, free=r.free, age_policy=r.age_policy,
            genres=r.genre_raw, status=r.status_raw, recurrence=r.recurrence_raw,
            eb_series=str(ex.get("series_id")) if ex.get("series_id") else None,
            organizer=r.organizer_name, desc_hash=r.description_hash,
            scope=r.scope, music_evidence_n=len(me) if isinstance(me, list) else 0, dj_evidence=r.dj_evidence,
            exclusion_signals=r.exclusion_signals, obs_kind=kind,
            lineup_text=ex.get("lineup_text"), times_text=ex.get("times_text") or ex.get("time_text"),
        ))
    obs = pd.DataFrame(rows)
    obs.to_parquet(WORK / "obs.parquet", index=False)
    print(f"obs {len(obs)}  perf {len(perf)}")
    print(obs.obs_kind.value_counts().to_string())
    return obs, perf


if __name__ == "__main__":
    build()
