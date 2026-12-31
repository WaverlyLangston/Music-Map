"""VenuePilot widget — tier 2 platform adapter.

The venue page carries `window.venuepilotSettings = {general: {accountIds: [..], server: 'https://www.venuepilot.co/'}}`
and the widget (widget.staging.venuepilot.com/.../vp-widget.umd.js) queries the public GraphQL endpoint
`<server>graphql` with `paginatedEvents(arguments: {accountIds, startDate, endDate, page})` (100 per page).
robots.txt of venuepilot.co: two `User-agent: *` groups (`Allow: /` and `Disallow: /`); merged per RFC 9309 the
allow wins (equal length), which is also how Python's robotparser reads it.
Shown by the widget: date, time (settings.displayTime: start or door), name, support line, promoter, age, Tickets.
No price in the widget. Performers only from the structured `announceArtists` list (never from the name).
config: account_ids: [..]; display_time: start|door; event_url: 'https://site/#/events/{id}' (optional);
  support_forms: extended (v5, The Bitter End only) — read more support-line shapes and give the bill its roles:
  'W/FW/A,B', 'W A & B', 'featuring A and B', 'HOLIDAY SHOW w/ A-B-C' (hyphens only when every part is a full name),
  'W/ Special Guest A'. The title is the headliner when it reads as an act (`title_act()`), support-line names are
  support; a line that opens with a with-marker but won't split into names becomes one performer string,
  headliner first (Waverly, 2026-12-21). A support line that is no lineup ('Album Release Show') still marks the
  title as the billed act; a two-act title ('A & B') with one side announced names the other (`co_bill()`). Venues without the key keep the v4 reading.
"""
from __future__ import annotations

import re

from ..settings import WINDOW_END, WINDOW_START
from ._util import post_json

VERSION = 5   # v5 (2026-12-21): config support_forms: extended (The Bitter End) — see bill_from()
SERVER = "https://www.venuepilot.co/graphql"
QUERY = """query ($accountIds:[Int!]!,$startDate:String!,$endDate:String,$search:String,$searchScope:String,$limit:Int,$page:Int){
 paginatedEvents(arguments:{accountIds:$accountIds,startDate:$startDate,endDate:$endDate,search:$search,searchScope:$searchScope,limit:$limit,page:$page}){
  collection{ id name date doorTime startTime endTime minimumAge promoter support description status websiteUrl
   announceArtists{ name website instagram spotify bandcamp facebook youtube }
   venue{ name } footerContent ticketsUrl }
  metadata{ currentPage totalPages totalCount } } }"""
LINK_KEYS = ("website", "instagram", "spotify", "bandcamp", "facebook", "youtube")


import unicodedata

WITH_RX = re.compile(r"^\s*(?:(?P<pre>[^/]*?)\s+)??(?:w/\s*(?:[a-z]{1,3}/\s*)?|w\s+|with\s+|featuring\s+|feat\.?\s+|ft\.?\s+)(?P<rest>.+)$", re.I)
GUEST_LEAD = re.compile(r"^(?:very\s+)?special\s+guests?\s*[:\-]?\s*", re.I)
# title words that mark a series, a format or a non-act (the title is then not taken as the headliner)
NOT_ACT_RX = re.compile(r"(?:'s\b|’s\b|\b(?:tribute|jam|marathon|presents?|private|event|circle|showcase|open mic|night|nights|"
                        r"festival|fest|celebration|party|songs of|benefit|radar)\b|[:@\d])", re.I)
ACT_SUFFIX = re.compile(r"\s+(?:live|holiday\s+(?:show|hang|special)|album\s+release(?:\s+show)?|record\s+release(?:\s+show)?)$", re.I)


def _fold(n: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", n or "") if not unicodedata.combining(c)).lower().strip()


def title_act(title: str | None) -> str | None:
    """The title as the headliner (Bitter End titles are the act's name): trailing 'Live' / 'Holiday Show' removed;
    None for series and format titles ("John Platt's On Your Radar", "... Tribute", "... Jam")."""
    from .squarespace_events import _is_name
    t = ACT_SUFFIX.sub("", re.sub(r"\s+", " ", title or "").strip())
    if not t or NOT_ACT_RX.search(t):
        return None
    return t if (_is_name(t) or _band_name(t)) else None


def _band_name(n: str) -> bool:
    """'Eddie D. and the Guarantee', 'Will Bernard And The Freelance Subversives': a name with an 'and the' / 'of the'."""
    from .squarespace_events import _is_name
    if not re.search(r"\s(?:and|&|of)\s+the\s", n, re.I) or len(n) > 60:
        return False
    return all(_is_name(x) for x in re.split(r"\s+(?:and|&|of)\s+the\s+", n, flags=re.I) if x) or \
        _is_name(re.sub(r"\s+(?:and|&|of)\s+the\s+", " ", n, flags=re.I))


def co_bill(title: str | None, arts: list[dict]) -> list[dict] | None:
    """'Natalie Wilson & Dennis' with only Natalie Wilson announced: a two-act title whose one side is an announced
    artist names the other act too; both lead, in title order (checker 2026-12-21)."""
    from .squarespace_events import _is_name
    parts = re.split(r"\s+&\s+", (title or "").strip())
    if len(parts) != 2 or not arts:
        return None
    known = {_fold(a["name"]): a for a in arts}
    if sum(_fold(x) in known for x in parts) != 1:
        return None
    other = next(x for x in parts if _fold(x) not in known)
    if not _is_name(other) or NOT_ACT_RX.search(other):
        return None
    out = [{**known[_fold(x)], "role": "headliner"} if _fold(x) in known else
           {"name": x, "role": "headliner", "name_basis": "title_pattern"} for x in parts]
    return out + [{**a, "role": "support"} for a in arts if _fold(a["name"]) not in {_fold(x) for x in parts}]


def bill_from(title: str | None, support: str | None) -> list[dict] | None:
    """v5 extended reading of a support line -> [{name, role}] in billing order, or None when the line is no lineup
    (no with-marker: 'Album Release Show', 'Winter Ball')."""
    from .squarespace_events import _clean_name, _is_name
    m = WITH_RX.match(support or "")
    if not m:
        return None
    rest = m.group("rest").strip()
    if "," not in rest and not re.search(r"\s&\s|\sand\s", rest, re.I) and "-" in rest:
        parts = [x.strip() for x in rest.split("-")]
        if not all(len(x.split()) >= 2 for x in parts):      # 'Jean-Luc Ponty' is one name
            parts = [rest]
    else:
        parts = re.split(r"\.?\s+(?:featuring|feat\.?|with)\s+|\s*,\s*(?:and\s+(?!the\b)|&\s*)?|\s+&\s+(?!the\b)|\s+and\s+(?!the\b)", rest, flags=re.I)
    names = [GUEST_LEAD.sub("", _clean_name(x)) for x in parts]
    names = [x for x in names if x]
    head = title_act(title)
    ok = names and all((_is_name(x) or _band_name(x)) and not re.fullmatch(r"(?:special\s+)?guests?|friends|more", x, re.I)
                       for x in names)
    if not ok:
        if not re.search(r"[A-Z][a-z]+\s+[A-Z][a-z]+", rest):     # 'w/ SPECIAL GUESTS!' names nobody
            return None
        bill = f"{head} w/ {rest}" if head else rest           # one string, headliner first (Waverly 2026-12-21)
        return [{"name": re.sub(r"\s+", " ", bill).strip(), "role": "headliner", "name_basis": "bill_string"}]
    out = [{"name": head, "role": "headliner", "name_basis": "title_pattern"}] if head else []
    out += [{"name": n, "role": "support" if head else "unknown"} for n in names
            if not head or _fold(n) != _fold(head)]
    return out


DJ_BY_RX = re.compile(r"\b(?:sounds|music|tunes)\s+by\s+(DJ\s+[^\s,.!]+)", re.I)


def lineup_in_text(html: str | None, listed: list[dict], place: str = "") -> list[dict]:
    """Opt-in (config lineup_description, 2026-12-30): acts the event text lists and the widget's artist list lacks.
    Three printed forms only, never prose: the lines under a 'LINEUP' heading; a short text of bare name lines most of
    which are listed artists; 'sounds by DJ X' / 'music by DJ X' (the artists a party plays are not performers)."""
    from difflib import SequenceMatcher
    from .squarespace_events import html_lines
    lines = [re.sub(r"\s+", " ", x).strip() for x in html_lines(html or "")]
    lines = [x for x in lines if x]
    clean = lambda x: re.sub(r"\s*\((?:live|dj set|dj)\)\s*$", "", x, flags=re.I).strip()  # noqa: E731
    same = lambda a, b: SequenceMatcher(None, _fold(a), _fold(b)).ratio() >= 0.85  # noqa: E731
    names: list[str] = []
    at = next((i for i, x in enumerate(lines) if re.fullmatch(r"line\s?-?up\s*:?", x, re.I)), None)
    if at is not None:
        for x in lines[at + 1:]:
            if re.match(r"\d", x) or len(x) > 45 or len(x.split()) > 6 or (place and _fold(x) == _fold(place)):
                break
            names.append(clean(x))
    elif 2 <= len(lines) <= 10 and all(len(x) <= 45 and len(x.split()) <= 6 and not re.search(r"\d|[.!?:@]", x) for x in lines):
        hit = sum(any(same(clean(x), a["name"]) for a in listed) for x in lines)
        if hit >= 2 and hit * 2 > len(lines):
            names = [clean(x) for x in lines]
    if not names:
        names = [m.group(1) for x in lines for m in DJ_BY_RX.finditer(x)]
    if not names:
        return listed
    out = []
    for n in names:
        a = next((a for a in listed if same(n, a["name"])), None)
        out.append(a or {"name": n, "act_list": True, "name_basis": "lineup_block"})
    return out + [a for a in listed if a not in out]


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
    def performers_v5(e: dict) -> list[dict]:
        """announceArtists (with their links) merged into the extended support-line bill, by folded name."""
        arts = [{"name": a.get("name"), "act_list": True, "links": {k: a.get(k) for k in LINK_KEYS if a.get(k)}}
                for a in e.get("announceArtists") or [] if a.get("name")]
        bill = bill_from(e.get("name"), e.get("support"))
        if not bill:
            return co_bill(e.get("name"), arts) or (
                [{"name": h, "role": "headliner", "name_basis": "title_pattern"}]
                if not arts and (e.get("support") or "").strip() and (h := title_act(e.get("name"))) else arts)
        if bill[0].get("name_basis") == "bill_string":
            return [*bill, *[{**a, "role": "support"} for a in arts if _fold(a["name"]) not in _fold(bill[0]["name"])]]
        by = {_fold(a["name"]): a for a in arts}
        out, used = [], set()
        if arts and not any(b["role"] == "headliner" for b in bill):
            # a listed artist the support line doesn't name leads (Hannah Bakke w/ Cate Rè)
            lead = [a for a in arts if _fold(a["name"]) not in {_fold(b["name"]) for b in bill}]
            out += [{**a, "role": "headliner"} for a in lead]
            used |= {_fold(a["name"]) for a in lead}
            bill = [{**b, "role": "support"} for b in bill]
        for b in bill:
            a = by.get(_fold(b["name"]))
            out.append({**(a or {}), **b, **({"links": a["links"]} if a else {})})
            used.add(_fold(b["name"]))
        out += [{**a, "role": "support"} for a in arts if _fold(a["name"]) not in used]
        return out
    disp = cfg.get("display_time", "start")
    extended = cfg.get("support_forms") == "extended"
    for e in coll:
        d = e.get("date")
        st, dr = (e.get("startTime") or "")[:5], (e.get("doorTime") or "")[:5]
        shown = st if disp == "start" else (dr or st)
        age = e.get("minimumAge")
        status = e.get("status") or ""
        out.append({
            "title": (e.get("name") or "").strip(), "start": f"{d}T{shown}:00" if d and shown else None, "date": d,
            "doors": f"{d}T{dr}:00" if d and dr and disp == "start" and (dr != st or cfg.get("doors_equal")) else None,   # v4: equal = not shown
            "time_text": shown or None, "end": None, "source_event_id": e.get("id"),
            "event_url": cfg["event_url"].format(id=e["id"]) if cfg.get("event_url") else None,
            "ticket_url": e.get("ticketsUrl") or None, "ticket_platform": "venuepilot" if e.get("ticketsUrl") else None,
            "performers": (performers_v5(e) if extended else
                           [{"name": a.get("name"), "act_list": True, "links": {k: a.get(k) for k in LINK_KEYS if a.get(k)}}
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
        if cfg.get("lineup_description"):
            out[-1]["performers"] = lineup_in_text(e.get("description"), out[-1]["performers"], cfg.get("place") or "")
        if cfg.get("lineup_bio") and out[-1]["performers"]:
            # opt-in (Soho Live): the text opens with one more act's own introduction, 'Lavelle is a rock/r&b artist.'
            from .squarespace_events import html_lines
            bio = re.match(r"([A-Z][\w'’.&-]*(?: [A-Z][\w'’.&-]*){0,3}) is an? (?:[\w/&-]+ ){0,4}(?:artist|band|singer|rapper|duo|trio)\b",
                           " ".join(html_lines(e.get("description") or "")))
            if bio and _fold(bio.group(1)) not in {_fold(a["name"]) for a in out[-1]["performers"]}:
                out[-1]["performers"].append({"name": bio.group(1), "name_basis": "lineup_block"})
        if not out[-1]["ticket_url"] and re.match(r"https?://", e.get("websiteUrl") or ""):
            out[-1]["extras"]["website_url"] = e["websiteUrl"]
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
