"""Viewcy (viewcy.com) — tier 2 platform adapter.

Venues embed Viewcy in an iframe (viewcyembed.com/<org>/... on Barbès, viewcy.com/calendar/o/<org> on Close Up);
both read the public organizer API `https://www.viewcy.com/api/o/<org>/courses` (upcoming only, one request).
A "course" is a show card; its `events` are the dated slots (two sets = two events = two observations).
Shown fields: name, date, start-end time, description, Tickets button (book_url). Viewcy shows no price before
checkout; the ticket price in the API includes fees and is kept in extras only. A price is taken only where the
description states one ("$20 suggested"). There is no lineup field; performers come only from a structured lineup in
the description ("Name - instrument" lines, as the Viewcy event page shows them; v2), never from titles.
config: org: <viewcy org slug>
"""
from __future__ import annotations

import re
from datetime import datetime

from ..extract import NY
from ._util import html_lines
from .squarespace_events import INSTR_RX, PLACEHOLDER_RX, _clean_name, _is_name, parse_lineup

LEAD_RX = re.compile(r"^\s*(?:with|featuring|feat\.?|starring)\s+", re.I)
SPLIT_RX = re.compile(r"\s*(?:;|//|\bw/|,\s*(?=[A-Z“\"])|\s+and\s+(?=[A-Z“\"]))\s*")
ENTRY_RXS = [re.compile(r"^(?P<n>[^:()/]{2,50}?)\s*(?:\s[-–—]\s*|[-–—]\s+|\s+-(?=[a-z])|\s*:\s+|\s+/\s*)(?P<i>[A-Za-z][^:()]{0,50}?)$"),
             re.compile(r"^(?P<n>[^()]{2,50}?)\s*\((?P<i>[^)]{1,40})\)$")]


def _entry(piece: str):
    piece = LEAD_RX.sub("", piece.strip(" .,;…*")).strip()
    for rx in ENTRY_RXS:
        m = rx.match(piece)
        if m:
            n = _clean_name(LEAD_RX.sub("", m.group("n")))
            inst = m.group("i")
            if inst[0].isupper() and not INSTR_RX.search(inst):     # 'Name - Something' that is no instrument
                continue
            if _is_name(n) or PLACEHOLDER_RX.match(n):
                return n, m.group("i").strip(" .,;")
    return None


def inline_lineup(lines: list[str]) -> list[dict]:
    """Lineups written inline or one per line with any instrument word (v3): 'With A - guitar; B - bass and C - drums',
    'A (reeds); B (bass), C (guitar)', 'A / sax w/ B / bass', 'Name : barriles' lines. All pieces of a line must parse
    (>= 2 per line, or >= 2 consecutive one-entry lines); names never come from titles."""
    out, run = [], []
    for ln in lines:
        pieces = [p for p in SPLIT_RX.split(ln or "") if p.strip(" .,;…*")]
        ents = [_entry(p) for p in pieces]
        if len(ents) >= 2 and all(ents):
            out += ([e for e in run if e not in out] if len(run) == 1 else []) + ents
            run = []
        elif len(ents) == 1 and ents[0]:
            run.append(ents[0])
            if len(run) == 2:
                out += run
            elif len(run) > 2:
                out.append(ents[0])
        else:
            run = []
    seen, res = set(), []
    for n, i in out:
        if n.lower() not in seen and not PLACEHOLDER_RX.match(n):
            seen.add(n.lower())
            res.append({"name": n, "instrument": i})
    return res

ACT_WORDS = (r"band|group|trio|quartet|quintet|sextet|septet|octet|duo|ensemble|orchestra|collective|project|singer|vocalist|"
             r"songwriter|musician|guitarist|pianist|drummer|bassist|violinist|fiddler|trumpeter|saxophonist|accordionist|percussionist|"
             r"trombonist|clarinetist|cellist|composer|bandleader")


def title_is_act(title: str, desc: str | None) -> str | None:
    """v5 (config title_act_from_description; Barbès): the title is the act when the description itself says so, 'Anbessa
    Orchestra is a seven piece group …'. Returns the act's name as the description writes it, else None."""
    t = re.sub(r"\s*\([^)]*\)\s*$", "", title or "").strip()
    if len(t) < 3:
        return None
    text = re.sub(r"\s+", " ", " ".join(html_lines(desc)))
    m = re.search(r"(?:^|(?<=[.!?] )|(?<=[\s“\"]))(" + re.escape(t) + r")[”\"]?(?:\s*\([^)]*\)|,[^.!?]{0,60},)?\s+(?:is|are|was)\s+[^.!?]{0,140}?\b(?:" +
                  ACT_WORDS + r")s?\b", text, re.I)
    return m.group(1) if m else None


VERSION = 6
API = "https://www.viewcy.com/api/o/{org}/courses"
PRICE_LINE = re.compile(r"\$\s?\d")


def _local(iso: str | None) -> str | None:
    """UTC 'Z' time -> New York ISO with offset (parse_start would read a bare UTC midnight as date-only)."""
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(NY).isoformat()
    except ValueError:
        return iso


def price_line(desc: str | None) -> str | None:
    for ln in html_lines(desc):
        if PRICE_LINE.search(ln) and len(ln) <= 120:
            return ln
    return None


def items_from(j: dict, source_url: str, fetched_at: str | None = None, title_act: bool = False,
               lineup: bool = True) -> list[dict]:
    out = []
    for c in j.get("data") or []:
        desc = c.get("description")
        ptxt = price_line(desc)
        tickets = c.get("tickets") or []
        free = None
        if not ptxt and tickets and all(float(t.get("price") or 0) == 0 for t in tickets) and \
                any(re.search(r"\bfree\b", t.get("name") or "", re.I) for t in tickets):
            ptxt, free = "Free", True
        extras = {"ticket_prices": [{"name": (t.get("name") or "").strip(), "price": t.get("price")} for t in tickets]
                  or None, "course_id": c.get("uuid"), "tags": c.get("tags") or None}
        lines = html_lines(desc)
        if len(lines) <= 2 and desc:      # flattened text: try breaking at ' / ' or ' • ' lineup separators
            lines = [x for ln in lines for x in re.split(r"\s+[/•|]\s+", ln)]
        perfs = parse_lineup(lines) if lineup else []    # v6: lineup: false (Jalopy) reads no lineup from text
        alt = inline_lineup(html_lines(desc)) if lineup else []
        if len(alt) > len(perfs):
            perfs = alt
        act = None if perfs or not title_act else title_is_act(c.get("name") or "", desc)
        if act:
            perfs = [{"name": act, "instrument": None, "name_basis": "lineup"}]
        title_l = (c.get("name") or "").lower()
        for p in perfs:
            p["role"] = "headliner" if p["name"].lower() in title_l else "band"
        if perfs and not any(p["role"] == "headliner" for p in perfs):
            for p in perfs:
                p["role"] = "unknown"
        for e in c.get("events") or []:
            out.append({"title": (c.get("name") or e.get("name") or "").strip(), "start": _local(e.get("starts_at")),
                        "end": _local(e.get("ends_at")), "source_event_id": e.get("uuid"), "event_url": c.get("url"),
                        "ticket_url": e.get("book_url") or c.get("url"), "ticket_platform": "viewcy",
                        "price_text": ptxt, "free": free, "performers": [dict(p) for p in perfs],
                        "performers_text": "; ".join(f"{p['name']} - {p['instrument']}" if p.get("instrument")
                                                     else p["name"] for p in perfs) or None, "billing_rule": False, "description": "\n".join(html_lines(desc)) or None,
                        "source_url": source_url, "fetched_at": fetched_at,
                        "extras": {k: v for k, v in extras.items() if v}})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    url = API.format(org=cfg["org"])
    j, p = ctx.get_json(url)
    if not j:
        ctx.stats["errors"].append(f"viewcy: no JSON from {url}")
        return []
    if j.get("has_more"):
        ctx.stats["errors"].append("viewcy: has_more=true (pagination not implemented)")
    return items_from(j, p.url, p.fetched_at, bool(cfg.get("title_act_from_description")),
                      lineup=cfg.get("lineup_from_description", True))
