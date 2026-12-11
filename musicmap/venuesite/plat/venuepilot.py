"""VenuePilot widget — tier 2 platform adapter.

The venue page carries `window.venuepilotSettings = {general: {accountIds: [..], server: 'https://www.venuepilot.co/'}}`
and the widget (widget.staging.venuepilot.com/.../vp-widget.umd.js) queries the public GraphQL endpoint
`<server>graphql` with `paginatedEvents(arguments: {accountIds, startDate, endDate, page})` (100 per page).
robots.txt of venuepilot.co: two `User-agent: *` groups (`Allow: /` and `Disallow: /`); merged per RFC 9309 the
allow wins (equal length), which is also how Python's robotparser reads it.
Shown by the widget: date, time (settings.displayTime: start or door), name, support line, promoter, age, Tickets.
No price in the widget. Performers only from the structured `announceArtists` list (never from the name).
config: account_ids: [..]; display_time: start|door; event_url: 'https://site/#/events/{id}' (optional)
"""
from __future__ import annotations

import re

from ..settings import WINDOW_END, WINDOW_START
from ._util import post_json

VERSION = 4
SERVER = "https://www.venuepilot.co/graphql"
QUERY = """query ($accountIds:[Int!]!,$startDate:String!,$endDate:String,$search:String,$searchScope:String,$limit:Int,$page:Int){
 paginatedEvents(arguments:{accountIds:$accountIds,startDate:$startDate,endDate:$endDate,search:$search,searchScope:$searchScope,limit:$limit,page:$page}){
  collection{ id name date doorTime startTime endTime minimumAge promoter support description status websiteUrl
   announceArtists{ name website instagram spotify bandcamp facebook youtube }
   venue{ name } footerContent ticketsUrl }
  metadata{ currentPage totalPages totalCount } } }"""
LINK_KEYS = ("website", "instagram", "spotify", "bandcamp", "facebook", "youtube")


def items_from(coll: list[dict], cfg: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    out = []
    from .squarespace_events import _clean_name, _is_name
    def support_names(txt: str) -> list[str]:
        """'w/ A, B, and C' (the widget's support line) -> [A, B, C]; all-or-nothing, never from the title (v2)."""
        m = re.match(r"^\s*(?:w/|w\s|with\s)\s*(.+)$", txt or "", re.I)
        if not m:
            return []
        parts = [_clean_name(x) for x in re.split(r"\s*,\s*(?:and\s+|&\s*)?|\s+&\s+|\s+and\s+", m.group(1))]
        parts = [x for x in parts if x]
        return parts if parts and all(_is_name(x) for x in parts) else []
    disp = cfg.get("display_time", "start")
    for e in coll:
        d = e.get("date")
        st, dr = (e.get("startTime") or "")[:5], (e.get("doorTime") or "")[:5]
        shown = st if disp == "start" else (dr or st)
        age = e.get("minimumAge")
        status = e.get("status") or ""
        out.append({
            "title": (e.get("name") or "").strip(), "start": f"{d}T{shown}:00" if d and shown else None, "date": d,
            "doors": f"{d}T{dr}:00" if d and dr and disp == "start" and dr != st else None,   # v4: equal = not shown
            "time_text": shown or None, "end": None, "source_event_id": e.get("id"),
            "event_url": cfg["event_url"].format(id=e["id"]) if cfg.get("event_url") else None,
            "ticket_url": e.get("ticketsUrl") or None, "ticket_platform": "venuepilot" if e.get("ticketsUrl") else None,
            "performers": ([{"name": a.get("name"), "act_list": True, "links": {k: a.get(k) for k in LINK_KEYS if a.get(k)}}
                            for a in e.get("announceArtists") or [] if a.get("name")]
                           + [{"name": n} for n in support_names(e.get("support"))
                              if n.lower() not in {(a.get("name") or "").lower() for a in e.get("announceArtists") or []}]),
            "performers_text": (e.get("support") or "").strip() or None,
            "age_text": (f"{age}+" if age else "all ages"),   # the widget prints "All ages" for 0 and for unset
            "status_text": status if status and status.lower() not in ("tickets", "free", "rsvp") else None,
            "description": e.get("description"), "room": None,
            "source_url": source_url, "fetched_at": fetched_at,
            "extras": {k: v for k, v in {"promoter": e.get("promoter"), "support": e.get("support") or None,
                                         "end_time": (e.get("endTime") or "")[:5] or None,
                                         "vp_status": status or None}.items() if v}})
    return out


def account_ids(ctx, cfg: dict) -> list[int]:
    """config account_ids, else read from the venue page's window.venuepilotSettings (v3)."""
    if cfg.get("account_ids"):
        return cfg["account_ids"]
    p = ctx.get(cfg["page_url"], max_age_h=24)
    m = re.search(r"accountIds\W{1,6}\[([\d,\s\"']+)\]", p.body or "")
    ids = [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []
    if not ids:
        ctx.stats["errors"].append("venuepilot: no accountIds on the page")
    return ids


def collect(ctx, cfg: dict) -> list[dict]:
    items, page = [], 1
    cfg = {**cfg, "account_ids": account_ids(ctx, cfg)}
    if not cfg["account_ids"]:
        return []
    while page <= 20:
        payload = {"query": QUERY, "variables": {"accountIds": cfg["account_ids"], "startDate": WINDOW_START.isoformat(),
                                                 "endDate": WINDOW_END.isoformat(), "search": "", "searchScope": "",
                                                 "page": page}}
        j, p = post_json(ctx, cfg.get("server", SERVER), payload)
        pe = ((j or {}).get("data") or {}).get("paginatedEvents")
        if not pe:
            ctx.stats["errors"].append(f"venuepilot: no data page {page}: {(p.body or '')[:120]}")
            break
        items += items_from(pe.get("collection") or [], cfg, cfg.get("page_url") or p.url, p.fetched_at)
        if page >= int((pe.get("metadata") or {}).get("totalPages") or 1):
            break
        page += 1
    return items
