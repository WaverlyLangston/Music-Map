"""AEG Presents event widget — tier 2 platform adapter (venue sites run by AEG Presents / The Bowery Presents).

The venue's calendar page (template app on aegwebprod.blob.core.windows.net) renders shows from a public JSON file:
  https://aegwebprod.blob.core.windows.net/json/events/<n>/events.json            one venue's own site (Racket, Webster Hall)
  https://aegwebprod.blob.core.windows.net/json/resources/8/events/<key>/events.json  The Bowery Presents' all-regions file
                                                          (terminal5nyc.com/calendar and the Brooklyn Steel page use it)
Each file is {"meta": {total, ...}, "events": [...]} and holds every upcoming event (the "rows" value is not a page
size: 654 of 654 in one file). Event pages on the sites are /events/detail?event_id=<eventId>, rendered from the same
record: title.eventTitleText (heading), title.supportingText (line under it), title.presentedByText (line above it),
"Doors h:mm, Show h:mm" (doorDateTime, eventDateTime; both printed even when equal), age, and a Buy Tickets button
(ticketing.url + "?skin=<venue.skinCode>" for AXS). No price is printed anywhere on the sites; the file's
ticketPriceLow/High are "$0" placeholders, so no price is emitted (G1: a blank beats a wrong value).
Performers (VS6: never split from a title without a checked pattern):
  - headliners: only names the file links as artists (<a href="/artists/<id>/...">Name</a> in title.headliners),
    with that artist's links from associations.headliners;
  - support: anchors in title.supporting, else title.supportingText split all-or-nothing into names at commas
    ("A, B, and C"; a leading "with"/"w/"/"special guest(s)" dropped; a trailing "(...)" kept out of the name);
    a part joined by "&"/"and"/"x" (one act or two?) or a part that is not a plain name leaves the line blank.
config: data_url; ticket_skin (the AXS skin the site's buttons add, used when the file's venue has no skinCode);
        aeg_venue_ids: ["<venue.venueId>", ...] (required for the multi-venue file);
        event_url: 'https://site/events/detail?event_id={id}'; page_url (the calendar page people use)
"""
from __future__ import annotations

import html as _html
import re
from urllib.parse import urlsplit

from ..tagging import set_aside
from ..settings import WINDOW_END, WINDOW_START
from ._util import html_lines

VERSION = 3   # v2: ticket_skin setting for files whose venue record has no skinCode (Racket)
# v3 (genre round): a support line with some linked acts keeps every act in page order (Webster Hall's Flatspot bill
# lost its unlinked acts); opt-in title_headliner_with_support (the heading is the headliner when a support line is
# printed under it and the heading has no ':' '|' presents / tour / tribute / night / party); exclude_presented_by.
ARTIST_A_RX = re.compile(r"""<a[^>]*href=["']?/artists/(\d+)[^>]*>(.*?)</a>""", re.I | re.S)
BUTTON_STATUSES = {"buy tickets", "get tickets", "tickets", "coming soon", "more info", "rsvp", "free", ""}
LEAD_RX = re.compile(r"^\s*(?:(?:with|w/)\s+)?(?:(?:very\s+)?special\s+guests?\b)?\s*[:\-–]?\s*", re.I)
LINK_KEYS = (("instagram", "instagram"), ("facebook", "facebook"), ("twitter", "twitter"), ("youtube", "youtube"),
             ("spotify", "spotify"), ("bandcamp", "bandcamp"), ("soundcloud", "soundcloud"), ("tiktok", "tiktok"),
             ("official website", "website"), ("website", "website"))


def _txt(s) -> str:
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def _links(entity: dict) -> dict:
    out = {}
    for ln in entity.get("links") or []:
        t, h = (ln.get("link_title") or "").lower(), ln.get("link_href")
        if not h:
            continue
        for needle, key in LINK_KEYS:
            if needle in t and key not in out:
                out[key] = h
                break
    return out


def _anchored(html_s: str | None, assoc: list[dict], role: str) -> list[dict]:
    by_id = {str(a.get("performerId")): a for a in assoc or [] if isinstance(a, dict)}
    out = []
    for pid, name in ARTIST_A_RX.findall(html_s or ""):
        n = _txt(name)
        if n:
            out.append({"name": n, "role": role, "links": _links(by_id.get(pid, {})) or None,
                        "extras_id": pid})
    return out


STOP_RX = re.compile(r"\b(?:from|by|performance|presents?|featuring|feat|ft|guests?|more|tba|tbd|friends|"
                     r"doors?|show|tickets?|pm|am)\b", re.I)
TOKEN_RX = re.compile(r"^[^\W\d_][\w$&.'’!+\-]*$")


def _plain_name(n: str) -> bool:
    """Stylised artist names the shared name rule leaves out ('echod', 'Ro$ama'): 1-5 word-like tokens, no digits."""
    toks = n.split()
    return 1 <= len(toks) <= 5 and len(n) <= 40 and all(TOKEN_RX.match(t) for t in toks) and not re.search(r"\d", n)


def support_names(txt: str | None) -> list[str]:
    """'A, B, and C' -> [A, B, C]; all-or-nothing (a part that is not a plain name drops the whole line)."""
    from .squarespace_events import PLACEHOLDER_RX, _clean_name, _is_name
    s = LEAD_RX.sub("", _txt(txt))
    if not s:
        return []
    parts = [p for p in re.split(r"\s*,\s*(?:and\s+|&\s*)?", s) if p.strip()]
    if any(re.search(r"\s(?:&|and|\+|x)\s", re.sub(r"\([^)]*\)", "", p), re.I) for p in parts):
        return []          # 'A & B' / 'A and B' / 'A x B': one act or two? left blank rather than guessed
    names = []
    for p in parts:
        p = re.sub(r"\s*\([^)]*\)\s*$", "", p)          # 'No Signal (FROSTTOP x RemK)' -> 'No Signal'
        n = _clean_name(p)
        if not n or PLACEHOLDER_RX.match(n) or STOP_RX.search(n) or not (_is_name(n) or _plain_name(n)):
            return []
        names.append(n)
    return names


def ticket_link(e: dict, cfg: dict | None = None) -> str | None:
    tk = e.get("ticketing") or {}
    u = tk.get("url") or tk.get("eventUrl") or tk.get("ticketURL")
    if not u:
        return None
    skin = (e.get("venue") or {}).get("skinCode") or (cfg or {}).get("ticket_skin")
    host = urlsplit(u).netloc.lower()
    if skin and host.endswith("axs.com") and "/events/" in u and "skin=" not in u:
        u += ("&" if "?" in u else "?") + f"skin={skin}"
    return u


def items_from(events: list[dict], cfg: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    want = {str(v) for v in cfg.get("aeg_venue_ids") or []}
    out = []
    for e in events:
        v = e.get("venue") or {}
        if want and str(v.get("venueId")) not in want:
            continue
        if e.get("active") is False or e.get("private") is True or e.get("publishStatus") not in (None, 1, "1"):
            continue
        when = e.get("eventDateTime") or ""
        if not re.match(r"\d{4}-\d{2}-\d{2}", when):
            continue                                     # 'TBD' dates
        d = when[:10]
        if not (WINDOW_START.isoformat() <= d <= WINDOW_END.isoformat()):
            continue
        date_only = bool(e.get("dateOnly") or e.get("hideEventTime"))
        t = e.get("title") or {}
        title = _txt(t.get("eventTitleText") or t.get("eventTitle") or t.get("headlinersText") or t.get("headliners"))
        assoc = e.get("associations") or {}
        perfs = _anchored(t.get("headliners"), assoc.get("headliners"), "headliner")
        anch = _anchored(t.get("supporting"), assoc.get("supportingActs"), "support")
        names = support_names(t.get("supportingText") or t.get("supporting"))
        if names:                  # v3: the whole line in page order; linked acts keep their links
            by = {a["name"].lower(): a for a in anch}
            sup = [by.get(n.lower()) or {"name": n, "role": "support"} for n in names]
        else:
            sup = anch
        if not perfs and sup and cfg.get("title_headliner_with_support"):
            h = _txt(t.get("headlinersText") or t.get("headliners"))
            if h and not re.search(r"[:|]|\b(?:presents?|tour|tribute|night|party)\b", h, re.I):
                perfs = [{"name": h, "role": "headliner"}]    # 'Strings from Paris' over 'Aaron Paris'
        seen = {p["name"].lower() for p in perfs}
        perfs += [p for p in sup if p["name"].lower() not in seen]
        for p in perfs:
            p.pop("extras_id", None)
        tk = e.get("ticketing") or {}
        st = (tk.get("status") or "").strip()
        doors = e.get("doorDateTime") or ""
        tku = ticket_link(e, cfg)
        out.append({
            "title": title, "title_raw": title, "event_name": title,
            "start": None if date_only else when[:16] + ":00", "date": d,
            "time_text": None if date_only else when[11:16],
            "doors": doors[:16] + ":00" if (doors[:10] == d and not date_only) else None,
            "end": None, "source_event_id": e.get("eventId"),
            "event_url": cfg["event_url"].format(id=e["eventId"]) if cfg.get("event_url") else None,
            "ticket_url": tku,
            "ticket_platform": ("axs" if tku and urlsplit(tku).netloc.lower().endswith("axs.com") else None),
            "performers": perfs, "performers_text": _txt(t.get("supportingText")) or None,
            "age_text": (e.get("age") or "").strip() or None,
            "status_text": st if st.lower() not in BUTTON_STATUSES else None,
            "description": "\n".join(html_lines(e.get("description"))) or None, "room": None,
            "source_url": source_url, "fetched_at": fetched_at,
            "extras": {k: x for k, x in {
                "aeg_venue_id": v.get("venueId"), "presented_by": _txt(t.get("presentedByText")) or None,
                "tour": _txt(t.get("tour")) or None, "aeg_ticket_status": st or None,
                "aeg_price_low": e.get("ticketPriceLow") if e.get("ticketPriceLow") not in (None, "$0", "$0.00") else None,
                "aeg_price_high": e.get("ticketPriceHigh") if e.get("ticketPriceHigh") not in (None, "$0", "$0.00") else None,
                "additional_dates": len(e.get("additionalDates") or []) or None}.items() if x}})
        if cfg.get("exclude_presented_by") and re.search(cfg["exclude_presented_by"], _txt(t.get("presentedByText")), re.I):
            set_aside(out[-1], "exclude_presented_by", _txt(t.get("presentedByText")))
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    j, p = ctx.get_json(cfg["data_url"], max_age_h=6)
    if not isinstance(j, dict):
        ctx.stats["errors"].append(f"aeg: no JSON from data_url ({p.status})")
        return []
    evs = j.get("events") or j.get("results") or []
    total = (j.get("meta") or {}).get("total")
    if isinstance(total, int) and total > len(evs):
        ctx.stats["errors"].append(f"aeg: file holds {len(evs)} of {total} events")
    if any(e.get("additionalDates") for e in evs):
        ctx.stats["errors"].append("aeg: events with additionalDates (only the main date is used)")
    if cfg.get("aeg_venue_ids") and not any(str((e.get("venue") or {}).get("venueId")) in
                                            {str(x) for x in cfg["aeg_venue_ids"]} for e in evs):
        ctx.stats["errors"].append("aeg: no event for the configured venue id")
    return items_from(evs, cfg, cfg.get("page_url") or p.url, p.fetched_at)
