#!/usr/bin/env python3
"""Export the web app's one data file from the linking stage's map points.

Writes app/public/data/app/app.json as described in docs/app/data-contract.md: venues, performers and events, where
each event carries a `show` block with the exact text for every slot the app displays (rules A1-A9 in docs/rules.md).
The app only places these strings; a null or empty value means the slot shows nothing.

    python scripts/export_app_data.py              # events from the 1st of the current month (America/New_York)
    python scripts/export_app_data.py --all        # every event in the map points
    python scripts/export_app_data.py --from 2026-12-06

Times: the source gives '8 pm', '7:30 pm', '12 am'. They become 24 h 'HH:MM'. The source `date` is the *night* of
the show (the event pipeline files after-midnight starts — before 6 am — under the evening before, see
musicmap/eventdisplay/linkinfo.py:night_of), so a start before 06:00 gets `startAt` on the next calendar day. Starts
from 6 am on are on `date` itself (e.g. GatherNYC's 11 am Sunday concerts).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from datetime import date as Date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
TZ = "America/New_York"
EARLY_MORNING_CUTOFF = "06:00"  # starts before this belong to the night of `date`

# ---------------------------------------------------------------------------------------------------------------------
# pure helpers (tested in tests/test_export_app_data.py)

_TIME_RE = re.compile(r"^\s*(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\.?\s*$", re.I)


def parse_time(v) -> str | None:
    """'8 pm' -> '20:00', '7:30 pm' -> '19:30', '12 am' -> '00:00', '12 pm' -> '12:00'; already-24h '20:15' kept;
    anything else -> None."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    s = str(v).strip().lower()
    if not s:
        return None
    m = _TIME_RE.match(s)
    if m:
        h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if not (1 <= h <= 12 and 0 <= mi < 60):
            return None
        h = h % 12 + (12 if ap == "p" else 0)
        return f"{h:02d}:{mi:02d}"
    m = re.match(r"^(\d{1,2}):(\d{2})$", s)
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
        return f"{int(m.group(1)):02d}:{m.group(2)}"
    return None


def start_at(date: str, start: str | None, doors: str | None) -> str | None:
    """Local wall-clock datetime of the start (else doors) on the real calendar day: before 06:00 is the next day."""
    t = start or doors
    if not t or not date:
        return None
    d = Date.fromisoformat(date)
    if t < EARLY_MORNING_CUTOFF:
        d += timedelta(days=1)
    return f"{d.isoformat()}T{t}"


def fold(s) -> str:
    """Lower-case, accents folded, '&'/'+' -> 'and', punctuation to spaces, single spaces."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = s.replace("&", " and ").replace("+", " and ").replace("’", "'").replace("'", "")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _core(s: str) -> str:
    """fold() without a leading 'the'."""
    f = fold(s)
    return f[4:] if f.startswith("the ") else f


# words allowed between performer names in an event name that is "just the performer names"
_JOINERS = {"with", "and", "featuring", "feat", "ft", "w", "x", "plus", "vs", "the", "b2b", "special", "guest",
            "guests", "s"}


def is_just_performers(name, performers: list[str]) -> bool:
    """True when the event name is the performer names, a subset of them, or a concatenation of them
    ('Jon Madof Trio with Yoshie Fruchter, Nate Rappaport'; 'Birdland Big Band' vs 'The Birdland Big Band')."""
    n = _core(name)
    if not n:
        return True
    names = sorted({_core(p) for p in performers if _core(p)}, key=len, reverse=True)
    if not names:
        return False
    rest = f" {n} "
    hit = False
    for p in names:
        pat = f" {p} "
        if pat in rest:
            rest = rest.replace(pat, " ")
            hit = True
    if not hit:
        return False
    return all(w in _JOINERS for w in rest.split())


def split_performers(v) -> list[str]:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return []
    return [p.strip() for p in str(v).split(" · ") if p.strip()]


def parse_cards(v) -> list[dict]:
    """performer_cards is JSON with literal NaN values; parse tolerantly."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return []
    s = str(v).strip()
    if not s:
        return []
    try:
        out = json.loads(s)  # json accepts NaN by default
    except ValueError:
        try:
            out = json.loads(re.sub(r"\bNaN\b", "null", s))
        except ValueError:
            return []
    return [c for c in out if isinstance(c, dict)] if isinstance(out, list) else []


def clean(v):
    """NaN/blank -> None; strings stripped."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def url(v) -> str | None:
    v = clean(v)
    if not v:
        return None
    return v if re.match(r"^https?://", v, re.I) else "https://" + v


def month_start_ny(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return now.astimezone(ZoneInfo(TZ)).date().replace(day=1).isoformat()


# ---------------------------------------------------------------------------------------------------------------------

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_day(d: str) -> str:
    """'2026-12-12' -> 'Sat Dec 12'."""
    x = Date.fromisoformat(d)
    return f"{DAYS[x.weekday()]} {MONTHS[x.month - 1]} {x.day}"


def fmt_clock(hhmm: str) -> str:
    """'20:00' -> '8:00 PM' (the app's clock style)."""
    h, m = int(hhmm[:2]), hhmm[3:5]
    return f"{h % 12 or 12}:{m} {'AM' if h < 12 else 'PM'}"


def fmt_sets(times: list[str]) -> str:
    """['19:00','20:45','22:15'] -> '7:00, 8:45 & 10:15 PM'; a set past midnight keeps its own AM."""
    parts = []
    for i, t in enumerate(times):
        h = int(t[:2])
        nxt = times[i + 1] if i + 1 < len(times) else None
        same = nxt is not None and ((int(nxt[:2]) < 12) == (h < 12))
        parts.append(f"{h % 12 or 12}:{t[3:5]}" + ("" if same else f" {'AM' if h < 12 else 'PM'}"))
    return ", ".join(parts[:-1]) + " & " + parts[-1] if len(parts) > 1 else parts[0]


def set_times(times_text, first: str | None) -> list[str]:
    """'7, 8:45 & 10:15 pm' (event display's times_text) -> ['19:00','20:45','22:15'], only when it starts at `first`."""
    t = clean(times_text)
    if not t or not first:
        return []
    out, pending = [], []
    for m in re.finditer(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?", t, re.I):
        pending.append((int(m.group(1)), m.group(2) or "00"))
        if m.group(3):
            for h, mm in pending:
                out.append(f"{h % 12 + (12 if m.group(3).lower() == 'pm' else 0):02d}:{mm}")
            pending = []
    return out if out and out[0] == first and len(out) > 1 else []


def performers_line(perfs: list[str], n: int = 3) -> str | None:
    """Up to n performers, then '+ N more' (A3)."""
    if not perfs:
        return None
    s = ", ".join(perfs[:n])
    return s + (f" + {len(perfs) - n} more" if len(perfs) > n else "")


def price_text(price) -> str:
    """A6: 'Free' / the listed price / 'price not listed'."""
    p = clean(price)
    if not p:
        return "price not listed"
    return "Free" if re.match(r"^free\b", p, re.I) and "rsvp" not in p.lower() else p


def build(points, performers_df, aliases_df, date_from: str | None) -> dict:
    core_perf = {}
    for r in performers_df.to_dict("records"):
        links = {}
        for key, col in (("website", "website_url"), ("bandcamp", "bandcamp_url"), ("spotify", "spotify_url"),
                         ("youtube", "youtube_url"), ("apple_music", "apple_music_url"),
                         ("soundcloud", "soundcloud_url"), ("tidal", "tidal_url"), ("deezer", "deezer_url"),
                         ("audiomack", "audiomack_url")):
            u = url(r.get(col))
            if u:
                links[key] = u
        core_perf[r["performer_id"]] = {"name": clean(r.get("display_name")), "links": links}

    rows = points.to_dict("records")
    rows = [r for r in rows if (clean(r.get("status")) or "").lower() not in ("cancelled", "canceled", "postponed")]
    if date_from:
        rows = [r for r in rows if str(r["date"]) >= date_from]
    rows.sort(key=lambda r: (str(r["date"]), r["event_id"]))

    venues = {}
    for r in rows:
        vid = r["venue_id"]
        if vid not in venues:
            venues[vid] = {"id": vid, "name": clean(r.get("venue_name")), "address": clean(r.get("venue_address")),
                           "borough": clean(r.get("borough")), "lat": round(float(r["lat"]), 6),
                           "lon": round(float(r["lon"]), 6), "website": url(r.get("venue_website")), "aliases": []}
    if aliases_df is not None and len(aliases_df):
        for a in aliases_df.to_dict("records"):
            if (clean(a.get("status")) or "confirmed") != "confirmed":
                continue
            v = venues.get(a.get("venue_id"))
            nm = clean(a.get("name_raw"))
            if v and nm and nm not in v["aliases"] and nm != v["name"]:
                v["aliases"].append(nm)

    events, used_perf = [], set()
    for r in rows:
        perfs = split_performers(r.get("performers"))
        by_name = {}
        for c in parse_cards(r.get("performer_cards")):
            pid, nm = clean(c.get("performer_id")), clean(c.get("name"))
            if pid and nm and pid in core_perf:
                by_name[fold(nm)] = pid
        pids = [by_name.get(fold(p)) for p in perfs]
        used_perf.update(p for p in pids if p)
        start, doors = parse_time(r.get("start")), parse_time(r.get("doors"))
        name = clean(r.get("event_name"))
        if name and is_just_performers(name, perfs):   # A1: a name that only repeats the performers is not shown
            name = None
        at = start_at(str(r["date"]), start, doors)
        sets = set_times(r.get("times_text"), start)
        venue = venues[r["venue_id"]]
        day = fmt_day(at[:10] if at else str(r["date"]))
        if sets:
            time = fmt_sets(sets)
        elif at:
            time = fmt_clock(at[11:16])
        else:
            time = "time not listed"
        tix, info = url(r.get("ticket_url")), url(r.get("info_url"))
        link = {"href": tix, "label": "tickets"} if tix else ({"href": info, "label": "event page"} if info else None)
        title = name or performers_line(perfs, 2) or venue["name"]
        search_text = " ".join(x for x in [venue["name"], *venue["aliases"], clean(r.get("event_name")),
                                           " ".join(perfs)] if x)
        events.append({
            "id": r["event_id"], "v": r["venue_id"], "date": str(r["date"]), "startAt": at,
            "performers": perfs, "pids": pids, "soldOut": (clean(r.get("status")) or "").lower() == "sold out",
            "show": {
                "name": name,                                   # event name line; null = nothing
                "performers": performers_line(perfs),           # performers line (always in the same place)
                "card": ", ".join(perfs[:2]) or None,           # map card's acts line
                "cardTime": fmt_clock(at[11:16]) if at else "time not listed",
                "day": day, "time": time, "when": f"{day} · {time}",
                "price": price_text(r.get("price")),
                "link": link,
                "label": f"{title} at {venue['name']}",         # accessible name for star / link buttons
                "search": fold(search_text),
            },
        })

    dates = [e["date"] for e in events]
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "tz": TZ,
        "range": {"from": date_from or (min(dates) if dates else None), "to": max(dates) if dates else None},
        "venues": sorted(venues.values(), key=lambda v: v["id"]),
        "performers": {k: core_perf[k] for k in sorted(used_perf)},
        "events": events,
    }


# Sources that list music venues or shows; two of them must know a place before the app names it without shows (A11).
MUSIC_LISTINGS = {"ohmyrockness", "donyc", "dice", "songkick", "nycjazzrecord", "bigapplejazz", "musicbrainz", "dodiy"}
SAME_LISTING = {"donyc_sitemap": "donyc", "dice_browse": "dice"}


def quiet_venues(core_df, sources: dict[str, str], have: set[str]) -> list[dict]:
    """A11: core venues without a listed event that at least two independent music listings know (and whose website is
    not dead), so a search can answer 'No upcoming events listed'. `sources`: venue_id -> JSON list of music sources."""
    out = []
    for r in core_df.to_dict("records"):
        vid = r["venue_id"]
        if vid in have or clean(r.get("site_status")) == "dead" or not clean(r.get("address")) or not clean(r.get("name")):
            continue
        known = {SAME_LISTING.get(s, s) for s in json.loads(sources.get(vid) or "[]")} & MUSIC_LISTINGS
        if len(known) < 2:
            continue
        out.append({"id": vid, "name": clean(r["name"]), "address": clean(r["address"]), "borough": clean(r.get("borough")),
                    "lat": round(float(r["lat"]), 6), "lon": round(float(r["lon"]), 6),
                    "website": url(r.get("website")), "aliases": []})
    return sorted(out, key=lambda v: v["id"])


def add_archived(live: dict, archived: list[dict], date_from: str | None, live_start: str) -> int:
    """Add the nights of earlier, archived months (data/archive/<month>/app/app.json) that fall before the live window
    starts and are not older than date_from, so the app has no gap while a new window is being gathered. Live rows win."""
    have = {e["id"] for e in live["events"]}
    venues = {v["id"]: v for v in live["venues"]}
    n = 0
    for a in archived:
        av = {v["id"]: v for v in a["venues"]}
        for e in a["events"]:
            if e["date"] >= live_start or (date_from and e["date"] < date_from) or e["id"] in have:
                continue
            have.add(e["id"])
            live["events"].append(e)
            venues.setdefault(e["v"], av[e["v"]])
            for pid in filter(None, e["pids"]):
                if pid in a["performers"]:
                    live["performers"].setdefault(pid, a["performers"][pid])
            n += 1
    if n:
        live["events"].sort(key=lambda e: (e["date"], e["id"]))
        live["venues"] = sorted(venues.values(), key=lambda v: v["id"])
        live["performers"] = {k: live["performers"][k] for k in sorted(live["performers"])}
        dates = [e["date"] for e in live["events"]]
        live["range"] = {"from": date_from or min(dates), "to": max(dates)}
    return n


def main(argv=None) -> int:
    import pandas as pd

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--all", action="store_true", help="export every event, whatever its date")
    g.add_argument("--from", dest="date_from", help="first date to export (YYYY-MM-DD)")
    ap.add_argument("--no-archive", action="store_true", help="leave out archived nights before the live window")
    ap.add_argument("--out", default=str(ROOT / "app/public/data/app"))
    a = ap.parse_args(argv)
    date_from = None if a.all else (a.date_from or month_start_ny())

    pts = pd.read_parquet(ROOT / "data/linking/event_points.parquet")
    perf = pd.read_parquet(ROOT / "data/core/performers.parquet")
    ap_path = ROOT / "data/core/venue_aliases.parquet"
    aliases = pd.read_parquet(ap_path) if ap_path.exists() else None
    out = build(pts, perf, aliases, date_from)
    n_arch = 0
    if not a.no_archive:
        sys.path.insert(0, str(ROOT))
        from musicmap import window
        arch = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "data/archive").glob("*/app/app.json"))]
        n_arch = add_archived(out, arch, date_from, window.START.isoformat())

    src = pd.read_parquet(ROOT / "data/dedupe/venues.parquet", columns=["venue_id", "music_sources"])
    out["quiet"] = quiet_venues(pd.read_parquet(ROOT / "data/core/venues.parquet"),
                                dict(zip(src.venue_id, src.music_sources)), {v["id"] for v in out["venues"]})

    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    for old in ("events", "venues", "performers", "search"):   # the four files this one replaced
        (od / f"{old}.json").unlink(missing_ok=True)
    (od / "app.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                                 encoding="utf-8")
    write_split(out, od)
    ev = out["events"]
    sh = [e["show"] for e in ev]
    print(f"app data: {len(ev)} events ({out['range']['from']} .. {out['range']['to']}), {len(out['venues'])} venues (+{len(out['quiet'])} without events), "
          f"{len(out['performers'])} performers; name shown {sum(bool(x['name']) for x in sh)}, "
          f"time listed {sum(x['time'] != 'time not listed' for x in sh)}, "
          f"price listed {sum(x['price'] != 'price not listed' for x in sh)}; "
          f"{n_arch} from archived months -> {od / 'app.json'}")
    return 0


def write_split(out: dict, od: Path) -> None:
    """The same data split for a fast first load (docs/app/data-contract.md, "Split files"): app/core.json holds
    everything but the events plus a day index, app/days/<YYYY-MM-DD>.json holds each listing date's events and
    app/weeks/<Monday>.json each Monday–Sunday week's (fewer, larger files for the background load).
    The app fetches core + the nearest days first and the other days in the background. app.json stays the one
    full file (archives, checks, tools)."""
    dd = od / "days"
    dd.mkdir(exist_ok=True)
    for f in dd.glob("*.json"):
        f.unlink()
    by: dict[str, list] = {}
    for e in out["events"]:
        by.setdefault(e["date"], []).append(e)
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    for d, evs in by.items():
        (dd / f"{d}.json").write_text(dump(evs), encoding="utf-8")
    wd = od / "weeks"
    wd.mkdir(exist_ok=True)
    for f in wd.glob("*.json"):
        f.unlink()
    weeks: dict[str, list] = {}
    for d in sorted(by):
        monday = (Date.fromisoformat(d) - timedelta(days=Date.fromisoformat(d).weekday())).isoformat()
        weeks.setdefault(monday, []).extend(by[d])
    for w, evs in weeks.items():
        (wd / f"{w}.json").write_text(dump(evs), encoding="utf-8")
    core = {k: v for k, v in out.items() if k != "events"}
    core["days"] = {d: len(evs) for d, evs in sorted(by.items())}
    core["weeks"] = sorted(weeks)
    (od / "core.json").write_text(dump(core), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
