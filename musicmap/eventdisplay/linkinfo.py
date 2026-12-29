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


# ------------------------------------------------------------------ LK1-LK4 ----
# Link rules from the map link check of 2026-12-26 (docs/events/link-rules.md). DRAFT, not vetted.
# LK1 Eventim / See Tickets white-label pages (wl.eventim.us, wl.seetickets.us) answer 200 with the show's title in
#     their metadata, then draw "This white label event URL does not exist." by script; the same event id opens on
#     www.eventim.us (checked for Kiwi Jr., Baby's All Right, 2026-12-26). Rewrite before checking or choosing.
def enabled() -> bool:
    """LK1-LK4 are opt-in (config/link_rules.json, off until reviewed); MUSICMAP_LINK_RULES=1/0 overrides it."""
    import os
    env = os.environ.get("MUSICMAP_LINK_RULES")
    if env in ("0", "1"):
        return env == "1"
    try:
        return bool(json.loads((Path(__file__).resolve().parents[2] / "config" / "link_rules.json")
                               .read_text(encoding="utf-8")).get("enabled"))
    except (OSError, ValueError):
        return False


WHITE_LABEL_RX = re.compile(r"^https?://wl\.(?:eventim|seetickets)\.us/event/([^/?#]+)/(\d+)", re.I)


# LK5: DoNYC prints some ticket links without their subdomain, and the bare address is a 404. The full address is known from
#      the other sources that link to the same pages (2026-12-28: 349 DICE, 90 Jazz at Lincoln Center, 57 VenuePilot links).
BARE_HOSTS = ((re.compile(r"^https?://(?:www\.)?dice\.fm/(?=[A-Za-z]?[0-9a-f]{10,}(?:[?#]|$))", re.I), "https://link.dice.fm/"),
              (re.compile(r"^https?://(?:www\.)?jazz\.org/(?=\d+/\d+(?:[/?#]|$))", re.I), "https://ticketing.jazz.org/"),
              (re.compile(r"^https?://(?:www\.)?venuepilot\.com/(?=e/)", re.I), "https://tickets.venuepilot.com/"))


def rewrite_link(u: str | None) -> str | None:
    """LK1: a white-label Eventim / See Tickets event address -> the same event on www.eventim.us. LK5: a ticket address
    that lost its subdomain gets it back."""
    if not isinstance(u, str) or not enabled():
        return u
    for rx, full in BARE_HOSTS:
        if rx.match(u.strip()):
            return rx.sub(full, u.strip())
    m = WHITE_LABEL_RX.match(u.strip())
    return f"https://www.eventim.us/event/{m.group(1)}/{m.group(2)}" if m else u


# LK2 addresses that are never one show's page, whatever the page says: search results, calendar files, embedded
#     widget files, festival-wide pages (Waverly 2026-12-21: "we want events at venues, not ... festivals").
SEARCH_RX = re.compile(r"(^|/)(search|find)(/|$)|[?&](q|query|keyword|keywords|search|term)=", re.I)
CALENDAR_FILE_RX = re.compile(r"(\.ics$|/calendar/ical/|/ical/?$|[?&]ical=)", re.I)
WIDGET_HOSTS = ("filesusr.com",)                  # Wix "embed HTML" files: an empty frame, not an event page
FESTIVAL_PAGES = (("winterjazzfest.com", re.compile(r"marathon", re.I)),)   # multi-venue nights, not one show's page


def not_event_page(u: str | None) -> str | None:
    """LK2: why this address can't be one show's page, or None."""
    if not isinstance(u, str) or not u or not enabled():
        return None
    h, p = host_of(u), path_of(u)
    q = u.split("?", 1)[1] if "?" in u else ""
    if SEARCH_RX.search(p) or SEARCH_RX.search("?" + q):
        return "search results"
    if CALENDAR_FILE_RX.search(p) or CALENDAR_FILE_RX.search("?" + q):
        return "calendar file"
    if any(h == w or h.endswith("." + w) for w in WIDGET_HOSTS):
        return "embedded widget file"
    if any((h == w or h.endswith("." + w)) and rx.search(p) for w, rx in FESTIVAL_PAGES):
        return "festival-wide page"
    return None


# LK3 pages that load (200) but say the page is gone. Read from the title the link check saved.
NOT_FOUND_TITLE_RX = re.compile(r"(page not found|\bnot found\b|\b404\b|does not exist|doesn['’]t exist|"
                                r"no longer (available|exists)|event (has )?(ended|expired|been removed)|"
                                r"has not launched|page (is )?unavailable)", re.I)
BRAND_ONLY_404 = {"viewcy.com": "viewcy"}         # Viewcy's 404 page is titled just "Viewcy"; events add the act


def soft_dead(rec) -> str | None:
    """LK3: a page that answered but says it is gone (or is a white-label page, LK1). rec: a link check row."""
    if not rec or not enabled():
        return None
    url = next((x for x in (rec.get("final_url"), rec.get("url")) if isinstance(x, str) and x), "")   # not NaN
    if WHITE_LABEL_RX.match(str(url)) or WHITE_LABEL_RX.match(str(rec.get("url") or "")):
        return "white-label page: event URL does not exist"
    titles = [x.strip() for x in (rec.get("page_title"), rec.get("og_title")) if isinstance(x, str) and x.strip()]
    if any(NOT_FOUND_TITLE_RX.search(t) for t in titles):
        return "page says not found"
    brand = BRAND_ONLY_404.get(host_of(url))
    if brand and titles and all(t.lower() == brand for t in titles):
        return "page says not found"
    return None


# LK4 how far a page that wasn't read (refused, never fetched, or read empty) can be trusted: by how its host's pages
#     read when they were read. A host whose read pages almost all worked is trusted; one never read is not.
HOST_STATS: dict[str, dict] = {}


def host_stats(ck: dict) -> dict[str, dict]:
    """host -> {read, ok, content}: pages read, of those working (not dead or soft dead), of those with a title or LD."""
    st: dict[str, dict] = {}
    for r in ck.values():
        o = r.get("outcome")
        if o not in ("live", "redirected", "dead"):
            continue
        h = host_of(r.get("url"))
        d = st.setdefault(h, {"read": 0, "ok": 0, "content": 0})
        d["read"] += 1
        if o != "dead" and not soft_dead(r):
            d["ok"] += 1
            if (r.get("page_title") or "").strip() or (r.get("n_ld_events") or 0) > 0:
                d["content"] += 1
    HOST_STATS.clear()
    HOST_STATS.update(st)
    return st


def host_trusted(u: str) -> bool:
    if not enabled():
        return False
    d = HOST_STATS.get(host_of(u))
    return bool(d) and d["read"] >= 5 and d["ok"] / d["read"] >= 0.9


def host_renders_content(u: str) -> bool:
    """Pages on this host normally show a title or event data to a plain fetch (so an empty one is a sign of trouble)."""
    if not enabled():
        return False
    d = HOST_STATS.get(host_of(u))
    return bool(d) and d["ok"] >= 5 and d["content"] / d["ok"] >= 0.8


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
