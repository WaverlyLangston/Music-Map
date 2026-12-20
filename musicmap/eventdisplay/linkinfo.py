"""Read the link checks and decide, per (event, URL), whether the fetched page is this event."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from musicmap.eventdisplay.common import OUT
from musicmap.eventdisplay.text import similar

PRIMARY = re.compile(r"(^|\.)(dice\.fm|link\.dice\.fm|eventbrite\.com|ra\.co|ticketmaster\.com|livenation\.com|"
                     r"axs\.com|seetickets\.us|etix\.com|tixr\.com|humanitix\.com|partiful\.com|ticketweb\.com|"
                     r"venuepilot\.(com|co)|kyd\.to|kydlabs\.com|eventim\.us|ovationtix\.com|ticketleap\.com|"
                     r"showclix\.com|simpletix\.com|universe\.com|fareharbor\.com|aftontickets\.com|shotgun\.live|"
                     r"posh\.vip|tickettailor\.com|prekindle\.com|holdmyticket\.com|ticketspice\.com|"
                     r"brownpapertickets\.com|eventcreate\.com|luma\.com|lu\.ma|withfriends\.co|tix\.com|"
                     r"freshtix\.com|ticketstripe\.com|showpass\.com|zeffy\.com|givebutter\.com|wl\.eventim\.us|"
                     r"thundertix\.com|tockify\.com|squadup\.com|eventeny\.com|ticketsauce\.com|smallslive\.com)$", re.I)
RESALE = re.compile(r"(^|\.)(stubhub\.com|vividseats\.com|seatgeek\.com|tickpick\.com|gametime\.co|viagogo\.com|"
                    r"ticketnetwork\.com|tickets-center\.com|ticketsmarter\.com|ticketcity\.com|"
                    r"eventticketscenter\.com|ticketliquidator\.com|megaseats\.com|cheaptickets\.com|"
                    r"rateyourseats\.com|scorebig\.com|goldstar\.com)$", re.I)
AGGREGATOR = re.compile(r"(^|\.)(donyc\.com|allevents\.in|songkick\.com|ohmyrockness\.com|nyc-noise\.com|"
                        r"clubfreetime\.com|jambase\.com|salsavida\.com|nycjazzrecord\.com|bandsintown\.com|"
                        r"nycnewyears\.com|events\.brooklynpaper\.com|amny\.com|timeout\.com|nycgo\.com|"
                        r"classicalvoiceamerica\.org|evvnt\.com|feverup\.com|eventbrite\.com/d/)$", re.I)
ADDON_RX = re.compile(r"(merch|parking|addon|add-on|upgrade|gift-?card|membership|donat)", re.I)
GENERIC_PATH = re.compile(r"^/?((events?|calendar|shows?|tickets?|music|whats-on|schedule|upcoming|concerts?)/?)?$",
                          re.I)


def host_of(u: str | None) -> str:
    m = re.match(r"(?:https?://)?([^/?#]+)", u or "", re.I)
    return re.sub(r"^www\d?\.", "", m.group(1).lower()) if m else ""


def path_of(u: str | None) -> str:
    m = re.match(r"(?:https?://)?[^/?#]+([^?#]*)", u or "", re.I)
    return m.group(1) if m else ""


def tier(u: str) -> str:
    h = host_of(u)
    if RESALE.search(h):
        return "resale"
    if PRIMARY.search(h) and not h.endswith("smallslive.com"):
        return "seller"
    if AGGREGATOR.search(h):
        return "aggregator"
    return "other"   # venue sites and smaller box offices


def load_checks() -> pd.DataFrame:
    parts = sorted((OUT / "link_checks").glob("part_*.parquet"))
    if not parts:
        return pd.DataFrame(columns=["canon", "url", "outcome"])
    df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    # the latest look wins, except that a refusal or a network error never replaces a page that was read before
    df["_read"] = df["outcome"].isin(["live", "redirected", "dead"])
    df = df.sort_values(["_read", "fetched_at"], kind="stable")
    return df.drop_duplicates("canon", keep="last").drop(columns="_read").sort_index()


def ld_list(row) -> list[dict]:
    v = row.get("ld_events") if isinstance(row, dict) else getattr(row, "ld_events", None)
    if not isinstance(v, str) or not v:
        return []
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return []


def local_dt(v):
    """JSON-LD date/time -> (YYYY-MM-DD, HH:MM) in New York time; offsets and Z converted, naive kept."""
    if not isinstance(v, str) or len(v) < 10:
        return None, None
    from dateutil import parser as dp
    from dateutil import tz
    try:
        d = dp.isoparse(v) if "T" in v or len(v) == 10 else dp.parse(v)
    except (ValueError, OverflowError):
        return v[:10], None
    if d.tzinfo is not None:
        d = d.astimezone(tz.gettz("America/New_York"))
    has_time = "T" in v or ":" in v
    return d.strftime("%Y-%m-%d"), (d.strftime("%H:%M") if has_time else None)


def night_of(v) -> str | None:
    """Calendar night of a JSON-LD start: local date, after-midnight starts (before 6 am) belong to the evening before."""
    d, t = local_dt(v)
    if d and t and t < "06:00":
        from datetime import date, timedelta
        y, m, dd = map(int, d.split("-"))
        return (date(y, m, dd) - timedelta(days=1)).isoformat()
    return d


def match_ld(evs: list[dict], date: str | None, names: list[str], perfs: list[str]) -> tuple[dict | None, str]:
    """Pick the JSON-LD Event on the page that is this event. Returns (node, verdict) with verdict in
    same / same_name_other_date / other_event / no_ld / ambiguous."""
    if not evs:
        return None, "no_ld"
    best, bs = None, -1.0
    for n in evs:
        nm = n.get("name") or ""
        s_name = max([similar(nm, x) for x in names if x] + [0])
        pl = [p for p in (n.get("performers") or []) if p]
        s_perf = max([similar(a, b) for a in pl for b in perfs] + [0]) if pl and perfs else 0
        s = max(s_name, s_perf)
        d = night_of(n.get("startDate"))
        if date and (d == date or local_dt(n.get("startDate"))[0] == date):
            s += 0.5
        if s > bs:
            best, bs = n, s
    d = night_of(best.get("startDate"))
    if date and local_dt(best.get("startDate"))[0] == date:
        d = date
    nm_ok = bs - (0.5 if (date and d == date) else 0) >= 0.6
    if date and d == date and nm_ok:
        return best, "same"
    if date and d == date and len(evs) == 1:
        return best, "same"          # single event on a page linked from this event, right date
    if nm_ok and d and date and d != date:
        # a page of a recurring show lists several dates: other date only if no node has ours
        return best, ("same_name_other_date" if len(evs) == 1 else "ambiguous")
    if len(evs) == 1 and d and date and d != date:
        return best, "other_event"
    return best, "ambiguous"
