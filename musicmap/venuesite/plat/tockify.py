"""Tockify calendar embed — tier 2 platform adapter (side work, vet-venue-map-work; not vetted).

A venue page with `<div data-tockify-component="calendar" data-tockify-calendar="<calname>">` draws its shows from
Tockify's public event feed (no key, no sign-in):
  https://tockify.com/api/ngevent?calname=<calname>&max=<n>&startms=<epoch ms>
-> {"events": [...], "metaData": {"hasNext": bool, ...}}. Each event:
  eid {uid, tid (= start ms of this occurrence), rid}, when {start {millis, tzid, offset}, end {...}, allDay},
  content {summary.text (title), description.text (first ~400 characters only), customButtonText/Link (optional),
  place/location (optional)}, status.name ('scheduled', 'cancelled'), kind ('singleton', 'repeat', 'rdate').
Times are the venue's wall clock: millis + offset. A start before 06:00 is left as the calendar date; the shared
extract step moves it to the previous night. The event page people can open is
  https://tockify.com/<calname>/detail/<uid>/<tid>, plus /<rid> when rid is nonzero
  (occurrences of a repeating series, e.g. Sunny's).
tockify.com/robots.txt disallows /api/ for all agents; robots.txt is read but not enforced in venue collection
(decision 2026-12-10, rule VS5), so every feed request is logged and flagged `robots_disallowed` by the shared Ctx.
No price is emitted (none of the feeds carries one). Titles go through the shared per-venue `title_performers` config.
config: calname; page_url (the venue's calendar page); lineup: 'name_dash_instrument' (Seeds: the description is
        only 'Name - Instrument Name - Instrument ...'); max_pages (default 6, 200 events a page)
"""
from __future__ import annotations

import html as _html
import re
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from ..settings import WINDOW_END, WINDOW_START

VERSION = 2   # v2 (genre round, opt-in age_from_text): an age stated in the description ("All welcome, 21 and older.")
AGE_TEXT_RX = re.compile(r"\b(all ages|(?:18|21)\s*(?:\+|and (?:older|over|up)))", re.I)
NY = ZoneInfo("America/New_York")
FEED = "https://tockify.com/api/ngevent"
PAGE = 200
INSTR = (r"(?:alto|tenor|soprano|baritone|bari|sax(?:ophone)?|bass|double|upright|electric|acoustic|drums?|piano|"
         r"keys|keyboards?|rhodes|organ|synths?|guitars?|trumpet|cornet|flugelhorn|trombone|tuba|clarinet|flute|"
         r"violin|viola|cello|vibes|vibraphone|marimba|percussion|electronics|voice|vocals?|harp|accordion|banjo|"
         r"mandolin|oud|tabla|turntables)")
LINEUP_RX = re.compile(r"\s*(?P<name>[A-Z][^\s-]*(?:\s+[A-Z][^\s-]*){1,3})\s+[-–]\s+"
                       r"(?P<inst>" + INSTR + r"(?:\s*(?:,|&|/|\band\b)?\s*" + INSTR + r")*)(?=\s|$)", re.I)
NAME_RX = re.compile(r"^[A-Z][\w'’.-]*(?:\s+[A-Z][\w'’.-]*){1,3}$")


def _txt(s) -> str:
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _local(w: dict | None) -> datetime | None:
    if not w or w.get("millis") is None:
        return None
    off = w.get("offset")
    if off is not None:
        return datetime.fromtimestamp((w["millis"] + off) / 1000, tz=timezone.utc).replace(tzinfo=None)
    return datetime.fromtimestamp(w["millis"] / 1000, tz=NY).replace(tzinfo=None)


def lineup(desc: str | None) -> list[tuple[str, str]]:
    """'Charlotte Greve - Alto Sax Chris Tordini - Bass' -> [(name, instrument), ...]; all-or-nothing: the whole
    text has to be such pairs, otherwise nothing."""
    s = _txt(desc)
    if not s:
        return []
    out, pos = [], 0
    while pos < len(s):
        m = LINEUP_RX.match(s, pos)
        if not m or not NAME_RX.match(m.group("name").strip()):
            return []
        out.append((m.group("name").strip(), m.group("inst").strip()))
        pos = m.end()
        while pos < len(s) and s[pos] in " ,;":
            pos += 1
    return out


def _night(dt: datetime) -> date:
    return (dt - timedelta(hours=6)).date() if dt.time() < time(6) else dt.date()


def items_from(events: list[dict], cfg: dict, source_url: str, fetched_at: str | None = None) -> list[dict]:
    cal = cfg["calname"]
    out, seen = [], set()
    for e in events:
        eid = e.get("eid") or {}
        key = (str(eid.get("uid")), str(eid.get("tid")))
        if key in seen:
            continue
        seen.add(key)
        w = e.get("when") or {}
        st = _local(w.get("start"))
        if st is None:
            continue
        all_day = bool(w.get("allDay"))
        if not (WINDOW_START <= (st.date() if all_day else _night(st)) <= WINDOW_END):
            continue
        en = _local(w.get("end"))
        c = e.get("content") or {}
        title = _txt((c.get("summary") or {}).get("text"))
        desc = _txt((c.get("description") or {}).get("text"))
        status = ((e.get("status") or {}).get("name") or "").strip().lower()
        perfs = []
        if cfg.get("lineup") == "name_dash_instrument":
            low = title.lower()
            for n, inst in lineup(desc):
                perfs.append({"name": n, "role": "headliner" if n.lower() in low else "band", "instrument": inst})
        btn = c.get("customButtonLink")
        out.append({
            "title": title, "title_raw": title,
            "start": None if all_day else st.strftime("%Y-%m-%dT%H:%M:00"),
            "date": st.date().isoformat(), "time_text": None if all_day else st.strftime("%H:%M"),
            "doors": None,
            "end": en.strftime("%Y-%m-%dT%H:%M:00") if (en and not all_day and en > st) else None,
            "source_event_id": f"{eid.get('uid')}-{eid.get('tid')}",
            "event_url": (f"https://tockify.com/{cal}/detail/{eid.get('uid')}/{eid.get('tid')}"
                          + (f"/{eid.get('rid')}" if eid.get("rid") else "")),
            "ticket_url": btn if btn and re.match(r"https?://", btn) else None,
            "ticket_platform": None,
            "performers": perfs, "performers_text": (desc if perfs else None),
            "billing_rule": False,
            "age_text": (re.sub(r"(?i)\band older\b", "and over", AGE_TEXT_RX.search(desc).group(1)) if cfg.get("age_from_text") and desc and AGE_TEXT_RX.search(desc) else None),
            "status_text": status if status and status != "scheduled" else None,
            "description": desc or None, "room": None,
            "source_url": source_url, "fetched_at": fetched_at,
            "extras": {k: x for k, x in {
                "tockify_calname": cal, "tockify_kind": e.get("kind"), "tockify_all_day": all_day or None,
                "tockify_button_text": _txt(c.get("customButtonText")) or None,
                "description_truncated": (len(desc) >= 390) or None}.items() if x}})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    cal = cfg["calname"]
    start_ms = int(datetime.combine(WINDOW_START, time(6), tzinfo=NY).timestamp() * 1000)
    end_ms = int(datetime.combine(WINDOW_END + timedelta(days=1), time(6), tzinfo=NY).timestamp() * 1000)
    evs, fetched_at, ms = [], None, start_ms
    for _ in range(int(cfg.get("max_pages", 6))):
        j, p = ctx.get_json(FEED, params={"calname": cal, "max": PAGE, "startms": ms}, max_age_h=6)
        if not isinstance(j, dict):
            ctx.stats["errors"].append(f"tockify: no JSON for {cal} ({p.status})")
            break
        fetched_at = fetched_at or p.fetched_at
        page = j.get("events") or []
        evs += page
        last = max(((e.get("when") or {}).get("start") or {}).get("millis") or 0 for e in page) if page else 0
        if not (j.get("metaData") or {}).get("hasNext") or not page or last >= end_ms or last <= ms:
            break
        ms = last          # the next page starts at the last start seen; repeats are dropped by uid+tid
    else:
        ctx.stats["errors"].append(f"tockify: {cal} still had more pages after max_pages")
    if not evs:
        ctx.stats["errors"].append(f"tockify: no events in feed {cal}")
    return items_from(evs, cfg, cfg.get("page_url") or FEED, fetched_at)
