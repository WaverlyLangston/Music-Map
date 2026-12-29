"""Live Nation venue pages (livenation.com/venue/<id>/... or venue.<name>.com/events/upcoming) — tier 2 platform
adapter (genre round, 2026-12-20; Gramercy Theatre and Irving Plaza).

The list page carries one schema.org MusicEvent JSON-LD block per show (name, start with offset, performers, the
livenation.com event link), read by the shared `jsonld` reader. Live Nation tags comedy and talks as MusicEvent too,
and the list has no ticket link. Each in-window event page (/event/<discovery id>/<slug>) embeds the event's own data
(escaped JSON): the Ticketmaster purchase url, `segment` ("Music", "Arts & Theatre", ...), `genre` ("Metal",
"Comedy"), and `important_info` ("Doors open 7PM", "Age Restriction: 16+"). Read once per event (24 h cache):
  ticket_url  the `url` of the block whose discovery_id is the page's own (upsells such as "Coat Check - ... Not a
              Concert Ticket" are other blocks and are never taken)
  categories  [segment, genre] in extras, for the config's include_category (the site's own classification)
  doors, age  from important_info, only when stated there; a stated "SHOW - 8:00 PM" is the start
A page that can't be read keeps the list facts and gets the category "page not read" (kept by the config's filter,
so a failed fetch never drops a show). v3: a second listing of the same show (same date, same first title word,
no Ticketmaster link on its event page, e.g. a TicketWeb copy) is dropped (v4: copies have event pages too).
"""
from __future__ import annotations

import json
import re

from .. import adapters as AD

VERSION = 6
DOORS_RX = re.compile(r"\bdoors?(?:\s+open)?(?:\s+at)?\s*[-:]?\s*(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)", re.I)
SHOW_RX = re.compile(r"\bshow(?:\s*time)?\s*[-:]\s*(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)", re.I)
AGE_RX = re.compile(r"age restriction:\s*(all ages|\d{2}\s*\+|\d{2} and (?:over|up))", re.I)


TITLE_SUPPORT_RX = re.compile(r"\b(?:w/|with special guests?:?)\s+(.+)$", re.I)


def _nm(x) -> str:
    return x if isinstance(x, str) else str((x or {}).get("name") or "")


def _field(block: str, key: str) -> str | None:
    m = re.search(r'"%s":"((?:[^"\\]|\\.)*)"' % re.escape(key), block)
    if not m:
        return None
    try:
        return json.loads(f'"{m.group(1)}"')
    except json.JSONDecodeError:
        return m.group(1)


def event_facts(body: str, discovery_id: str) -> dict:
    """The page's own event block -> {ticket_url, segment, genre, info}. Empty dict when it isn't there."""
    txt = (body or "").replace('\\"', '"').replace("\\\\", "\\")
    i = txt.find(f'"discovery_id":"{discovery_id}"')
    if i < 0:
        return {}
    block = txt[i: i + 12000]
    nxt = block.find('"discovery_id":"', 20)          # stop at the next event block (upsells, other dates)
    head = block[:nxt] if nxt > 0 else block
    out = {"ticket_url": _field(head, "url")}
    if out["ticket_url"] and "ticketmaster.com" not in out["ticket_url"]:
        out["ticket_url"] = None
    # genre / segment / important_info follow the ticket url inside the same block (before the artists list)
    for k in ("genre", "segment", "important_info"):
        out[k] = _field(block[: block.find('"artists":') if '"artists":' in block else len(block)], k)
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items = AD.jsonld(ctx, cfg)
    for it in items:
        if cfg.get("drop_performers"):          # a theme party tied to an unrelated artist page ("Y2k")
            it["performers"] = [x for x in it.get("performers") or [] if not re.search(cfg["drop_performers"], _nm(x), re.I)]
        m = TITLE_SUPPORT_RX.search(it.get("title") or "") if cfg.get("title_support") else None
        if m and not any(m.group(1).strip().lower() == _nm(x).lower() for x in it.get("performers") or []):
            it["performers"] = [*(it.get("performers") or []), {"name": m.group(1).strip(), "role": "support", "name_basis": "title_support"}]
    for it in items:
        u = it.get("event_url") or ""
        m = re.search(r"/event/([A-Za-z0-9_-]+)", u)
        if not m or not AD.in_window_guess(it):
            continue
        q = ctx.get(u, max_age_h=24)
        f = event_facts(q.body, m.group(1)) if q.ok else {}
        cats = [x for x in (f.get("segment"), f.get("genre")) if x] or ["page not read"]
        it["extras"] = {**(it.get("extras") or {}), "categories": cats}
        if f.get("ticket_url") and not it.get("ticket_url"):
            it["ticket_url"], it["ticket_platform"] = f["ticket_url"], "ticketmaster"
        info = f.get("important_info") or ""
        dm, am = DOORS_RX.search(info), AGE_RX.search(info)
        if dm and not it.get("doors_text"):
            it["doors_text"] = dm.group(1)
        sm = SHOW_RX.search(info)
        if sm and it.get("start"):
            # "DOORS - 7:00 PM SHOW - 8:00 PM": the listed time is the doors; the stated show time is the start
            from ..extract import times_in
            hh = (times_in(sm.group(1)) or [None])[0]
            if hh:
                it["start"] = f"{str(it['start'])[:10]}T{hh}"
        if am and not it.get("age_text"):
            it["age_text"] = am.group(1)
        it["_ln_read"] = bool(f.get("ticket_url"))     # a Ticketmaster-sold Live Nation event
    # Gramercy lists some shows twice: the Live Nation event and a copy sold elsewhere (TicketWeb) whose event page
    # has no Ticketmaster link. A copy on the same date whose title starts with the same word is the same show.
    def _w(t):
        return (re.findall(r"[a-z0-9]+", (t or "").lower()) or [""])[0]

    def _k(it):
        return str(it.get("start") or it.get("date"))[:10], _w(it.get("title"))
    read = {_k(it) for it in items if it.get("_ln_read")}
    out = []
    for it in items:
        if not it.pop("_ln_read", False) and _k(it) in read:
            ctx.stats.setdefault("second_listings_dropped", []).append(it.get("title"))
            continue
        out.append(it)
    return out
