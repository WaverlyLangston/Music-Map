"""Jazz at Lincoln Center (jazz.org): Dizzy's Club + main-stage halls — tier 4.

The JSON-LD on /dizzys/ has one Event per *run* (first night only), so it undercounts sets. The calendar page
`/concerts-events/calendar/` (Sugar Calendar block, server-rendered for the current month) has one cell per
performance: `data-eventurl` = the TNEW ticketing page of that performance (ticketing.jazz.org/<production>/<perf>),
`data-calendarsinfo` = calendar name ("Dizzy's" or "Main Stage Performances"; the config's `rooms` maps these to venue
ids), `<time datetime>` start/end (local, floating) and the title. Past days of the month are not shown.
Each production's ticketing page (once per production, robots allow it) adds the "PERFORMANCE LINEUP" block
("Name, instrument" lines) when it has one, plus a "With special guests:" block after it. v2: each performance's
ticketing page is read (cfg `per_performance: true`) for its price — the server-rendered seating options
("Table Seating: $30.00 - $60.00"; Dizzy's) — and "Sold Out!". Main Stage seat maps render their prices in JS only,
so Main Stage price stays empty (accepted blank with the ticket link, Waverly 2026-12-21). v4 (Main Stage only):
a bold 'LINEUP:' paragraph is read, and a title that the page's description sets in bold is the headliner
(`main_stage_lineup`, `title_act`); players named only in the prose are not guessed (VS13). Crawl-delay 10 s.
"""
from __future__ import annotations

import html as H
import json
import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..settings import WINDOW_END, WINDOW_START

URL = "https://jazz.org/concerts-events/calendar/"


def _txt(el) -> str:
    return re.sub(r"[\s\xa0]+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_calendar(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for c in soup.select(".sugar-calendar-block__calendar-month .sugar-calendar-block__event-cell[data-eventurl]"):
        times = [t.get("datetime") for t in c.select(".sugar-calendar-block__event-cell__time time")]
        if not times or not times[0]:
            continue
        try:
            cals = [x.get("name") for x in json.loads(c.get("data-calendarsinfo") or "{}").get("calendars", [])]
        except json.JSONDecodeError:
            cals = []
        url = c["data-eventurl"]
        key = (url, times[0])
        if key in seen:
            continue
        seen.add(key)
        title = _txt(c.select_one(".sugar-calendar-block__event-cell__title")) or H.unescape(c.get("title") or "")
        m = re.search(r"ticketing\.jazz\.org/(\d+)/(\d+)", url)
        out.append({"start": times[0], "end": times[1] if len(times) > 1 else None, "title": title,
                    "ticket_url": url, "room": H.unescape(cals[0]) if cals else None,
                    "production": m.group(1) if m else url, "perf_id": m.group(2) if m else None,
                    "time_raw": _txt(c.select_one(".sugar-calendar-block__event-cell__time"))})
    return out


def _flat(prefix: str, v) -> dict:
    """Nested values as form fields, the way jQuery.post sends them: a[b][]=1&a[b][]=2."""
    if isinstance(v, dict):
        return {k2: x for k, w in v.items() for k2, x in _flat(f"{prefix}[{k}]", w).items()}
    if isinstance(v, (list, tuple)):
        return {f"{prefix}[]": list(v)} if v else {}
    return {prefix: "true" if v is True else "false" if v is False else "" if v is None else v}


def month_request(html: str, year: int, month: int) -> tuple[str, dict] | None:
    """The call behind the calendar's month arrows (admin-ajax `sugar_calendar_block_update`) -> (url, form fields)."""
    soup = BeautifulSoup(html, "lxml")
    box = soup.select_one(".sugar-calendar-block[data-attributes]")
    m = re.search(r"sugar_calendar_obj\s*=\s*", html)
    if box is None or not m:
        return None
    obj = json.JSONDecoder().raw_decode(html[m.end():])[0]
    val = lambda n: (box.select_one(f'input[name="{n}"]') or {}).get("value") or ""  # noqa: E731
    ids = lambda n: [x for x in val(n).split(",") if x]  # noqa: E731
    block = {"id": val("sc_calendar_id"), "attributes": json.loads(box["data-attributes"]), "calendars": [],
             "calendarsFilter": ids("sc_calendars_filter"), "venuesFilter": ids("sc_venues_filter"),
             "speakersFilter": ids("sc_speakers_filter"), "organizersFilter": ids("sc_organizers_filter"),
             "tagsFilter": ids("sc_tags_filter"), "day": 1, "month": month, "year": year, "search": "",
             "accentColor": box.get("data-accentcolor") or "", "display": "month", "visitor_tz_convert": 0,
             "visitor_tz": "America/New_York", "updateDisplay": False, "action": ""}
    return obj["ajax_url"], {"action": "sugar_calendar_block_update", "nonce": obj["nonce"], **_flat("calendar_block", block)}


def month_cells(ctx, page) -> list[dict]:
    """Performances of every month in the window: the page shows the current month, the rest come from its month call."""
    from ...window import months as window_months
    cells = parse_calendar(page.body)
    og = re.search(r'data-ogmonth="(\d+)"\s+data-ogyear="(\d+)"', page.body or "")
    for y, m in window_months():
        if og and (int(og.group(2)), int(og.group(1))) == (y, m):
            continue
        req = month_request(page.body, y, m)
        if req is None:
            ctx.stats["errors"].append("jalc: calendar block settings not found")
            break
        q = ctx.post_form(*req)
        if not q.ok:
            continue
        try:
            j = json.loads(q.body)
        except json.JSONDecodeError:
            j = {}
        data = j.get("data") if isinstance(j, dict) else None
        if not (isinstance(data, dict) and data.get("body")):
            ctx.stats["errors"].append(f"jalc {y}-{m:02d}: no month body ({(q.body or '')[:80]})")
            continue
        got = parse_calendar(f'<div class="sugar-calendar-block__calendar-month">{data["body"]}</div>')
        ctx.stats.setdefault("notes", []).append(f"jalc {y}-{m:02d}: {len(got)} performances in the month grid")
        cells += got
    return list({(c["ticket_url"], c["start"]): c for c in cells}.values())


def parse_lineup(html: str) -> tuple[list[dict], str | None, str | None]:
    """ticketing page -> (performers, title, description text)."""
    soup = BeautifulSoup(html, "lxml")
    title = _txt(soup.select_one(".tn-event-detail__title")) or None
    box = soup.select_one(".tn-event-detail__performance-details-container") or soup
    desc = _txt(box.select_one(".tn-event-detail__description")) or None
    h = next((x for x in box.find_all(["h3", "h4", "p", "strong"])
              if re.fullmatch(r"performance line\s*-?\s*up:?", _txt(x), re.I)), None)
    perfs = []
    blocks = []
    if h is not None:
        sibs = [x for x in h.find_next_siblings() if x.name in ("p", "ul", "div", "h2", "h3", "h4")]
        stop = next((i for i, x in enumerate(sibs) if x.name.startswith("h")), len(sibs))
        sibs = [x for x in sibs[:stop] if _txt(x)]
        if sibs:
            blocks.append((sibs[0], "unknown"))
            i = 1
            while i < len(sibs) and sibs[0].name == "div" and sibs[i].name == "div":   # v3: one <div> per line
                blocks.append((sibs[i], "unknown"))
                i += 1
            # "With special guests:" then another block of lines
            if i + 1 < len(sibs) and re.fullmatch(r"with special guests?:?", _txt(sibs[i]), re.I):
                blocks.append((sibs[i + 1], "band"))
        else:
            blocks.append((h.find_next(["p", "ul"]), "unknown"))
    for nxt, grole in blocks:
        if nxt is not None:
            for br in nxt.find_all("br"):
                br.replace_with("\x00")
            for li in nxt.find_all("li"):
                li.append("\x00")
            for line in nxt.get_text("").split("\x00"):
                line = re.sub(r"[\s\xa0]+", " ", line).strip(" ,")
                if not line:
                    continue
                parts = [x.strip() for x in line.split(",")]
                name, rest = parts[0], parts[1:]
                if rest and re.fullmatch(r"(jr|sr|ii|iii|iv)\.?", rest[0], re.I):   # "Ulysses Owens, Jr., drums"
                    name, rest = f"{name}, {rest[0]}", rest[1:]
                inst = ", ".join(rest)
                if re.fullmatch(r"(tbd|tba|tbc)\.?", name, re.I):
                    continue
                if len(name.split()) > 6:
                    break
                perfs.append({"name": name, "instrument": inst or None, "role": grole, "guest": grole == "band"})
        desc = desc
    return perfs, title, desc


MAIN_STAGE = "Main Stage Performances"


def main_stage_lineup(html: str) -> tuple[list[dict], set[str]]:
    """v4, Main Stage pages only (Dizzy's keeps parse_lineup): (a) a bold 'LINEUP:' heading inside a paragraph followed by
    '<strong>Name</strong>, instrument' lines split by <br> (Elio Villafranca: Florentina); (b) the names the
    description sets in bold (<strong>), used only to confirm that a title is an act (`main_stage_items`)."""
    soup = BeautifulSoup(html, "lxml")
    box = soup.select_one(".tn-event-detail__performance-details-container") or soup
    bold = {re.sub(r"[\s\xa0]+", " ", _txt(b)).strip(" ,.") for b in soup.find_all("strong")} - {""}
    h = next((x for x in box.find_all("strong") if re.fullmatch(r"line\s*-?\s*up:?", _txt(x), re.I)), None)
    if h is None or h.parent is None or h.parent.name != "p":
        return [], bold
    par = BeautifulSoup(str(h.parent), "lxml").p
    first = next(x for x in par.find_all("strong") if re.fullmatch(r"line\s*-?\s*up:?", _txt(x), re.I))
    first.decompose()
    for br in par.find_all("br"):
        br.replace_with("\x00")
    perfs = []
    for line in par.get_text("").split("\x00"):
        line = re.sub(r"[\s\xa0]+", " ", line).strip(" ,")
        if not line:
            continue
        name, _, inst = (x.strip() for x in line.partition(","))
        if re.fullmatch(r"(tbd|tba|tbc)\.?", name, re.I):
            continue
        if not inst or len(name.split()) > 9:          # a lineup line is 'Name, instrument'; prose ends the block
            break
        perfs.append({"name": name, "instrument": inst or None, "role": "unknown", "guest": False})
    return perfs, bold


ACT_TITLE_RX = re.compile(r"^(?P<act>[^:]+?)(?:\s+(?:and|&)\s+Friends)?(?::.*)?$", re.I)


def title_act(title: str, bold: set[str]) -> str | None:
    """Main Stage title as the headliner only when the page's description sets that same name in bold
    ('Dianne Reeves', 'Emmet Cohen and Friends' -> Emmet Cohen, 'Eliane Elias: Jobim Centennial Celebration')."""
    m = ACT_TITLE_RX.match(re.sub(r"\s+", " ", title or "").strip())
    act = m.group("act").strip() if m else None
    return act if act and act in bold else None


ZONE_RX = re.compile(r"(?:Table|Bar|General|Reserved|Standing)[A-Za-z ]*:\s*\$\s?(\d+(?:\.\d\d)?)(?:\s*-\s*\$\s?(\d+(?:\.\d\d)?))?")


def parse_price(html: str) -> dict:
    """performance page -> {price_text, min, max, sold_out}."""
    soup = BeautifulSoup(html, "lxml")
    opts = [_txt(o) for o in soup.select(".tn-zone-selector__option")]
    vals = [(float(m.group(1)), float(m.group(2) or m.group(1))) for o in opts for m in [ZONE_RX.search(o)] if m]
    sold = bool(re.search(r"\bsold\s*out!?", _txt(soup.select_one(".tn-event-detail") or soup), re.I)) and not vals
    if not vals:
        return {"price_text": None, "min": None, "max": None, "sold_out": sold}
    return {"price_text": "; ".join(o for o in opts if "$" in o)[:160], "min": min(v[0] for v in vals),
            "max": max(v[1] for v in vals), "sold_out": False}


HOUSE_RX = re.compile(r"(?:The )?Jazz at Lincoln Center Orchestra with Wynton Marsalis")


def title_role(name: str, i: int, lead: str, title: str) -> str:
    """The first player listed leads. 'with Kate Kortum and David Marino' bills both; 'X with Special Guest Y': Y is support."""
    if i == 0:
        return "headliner"
    if re.search(rf"special guests?:?\s+(?:.{{0,60}}?\b)?{re.escape(name)}\b", title, re.I):
        return "support"
    m = re.search(rf"{re.escape(lead)}\s*(,.*?|)(?:,|\band\b|&|/)\s*(?:and\s+)?{re.escape(name)}\b", title, re.I)
    if m and not re.search(r"\b(?:with|feat\w*|plus|guests?)\b|[:(]", m.group(1), re.I):
        return "headliner"                          # 'A and B', 'A, B, C, and D'
    return "band"


def title_spelling(name: str, title: str) -> str:
    """The lineup block's typing slips ('Cyrus Chestrnut') take the title's spelling when the title names the same person."""
    import difflib
    n = len(name.split())
    words = re.findall(r"[^\s,&/:()]+", title)
    chunks = [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)] if n >= 2 else []
    if name.lower() in title.lower():
        return name
    best = max(chunks, key=lambda c: difflib.SequenceMatcher(None, c.lower(), name.lower()).ratio(), default=None)
    ok = best and difflib.SequenceMatcher(None, best.lower(), name.lower()).ratio() >= 0.9 and best[0].isupper()
    return best if ok and best.split()[0][:3].lower() == name.split()[0][:3].lower() else name


def items_for(cells: list[dict], prods: dict[str, tuple], src: str, fetched_at: str | None,
              prices: dict | None = None, ms: dict | None = None) -> list[dict]:
    items = []
    for c in cells:
        perfs, _, desc = prods.get(c["production"], ([], None, None))
        if c.get("room") == MAIN_STAGE and ms is not None:
            mp, bold = ms.get(c["production"], ([], set()))
            perfs = perfs or mp
            if not perfs and not HOUSE_RX.search(c["title"]) and (act := title_act(c["title"], bold)):
                perfs = [{"name": act, "role": "headliner", "instrument": None, "name_basis": "title_pattern"}]
        perfs = [{**p, "name": title_spelling(p["name"], c["title"])} for p in perfs]
        if perfs and (perfs[0]["name"].split(",")[0].lower() in c["title"].lower()):
            perfs = [{**p, "role": title_role(p["name"], i, perfs[0]["name"], c["title"])} for i, p in enumerate(perfs)]
        elif not perfs and HOUSE_RX.search(c["title"]):      # the house orchestra, billed in the title, no lineup block
            perfs = [{"name": HOUSE_RX.search(c["title"]).group(0), "role": "headliner", "instrument": None}]
        pr = (prices or {}).get(c["ticket_url"]) or {}
        items.append({
            "title": c["title"], "start": c["start"], "end": c["end"], "time_text": c["time_raw"],
            "event_url": c["ticket_url"], "ticket_url": c["ticket_url"], "ticket_platform": "jalc_tnew",
            "source_event_id": c["perf_id"] or c["ticket_url"], "performers": perfs, "billing_rule": False,
            "performers_text": "; ".join(f"{p['name']}, {p['instrument'] or ''}".rstrip(", ") for p in perfs) or None,
            "description": desc, "room": c["room"], "source_url": src, "fetched_at": fetched_at,
            "price_text": pr.get("price_text"), "price_min": pr.get("min"), "price_max": pr.get("max"),
            "currency": "USD" if pr.get("min") is not None else None,
            "status_text": "sold out" if pr.get("sold_out") else None,
            "extras": {"production": c["production"]},
        })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("url", URL)
    p = ctx.get(url)
    if not p.ok:
        return []
    cells = []
    for c in month_cells(ctx, p):
        d = datetime.fromisoformat(c["start"]).date()
        if WINDOW_START <= d <= WINDOW_END:
            cells.append(c)
    prods = {}
    if cfg.get("lineups", True):
        for c in cells:
            if c["production"] in prods:
                continue
            q = ctx.get(c["ticket_url"], max_age_h=24)
            prods[c["production"]] = parse_lineup(q.body) if q.ok else ([], None, None)
    ms = {}                                                  # v4: Main Stage lineup reading
    for c in cells:
        if c.get("room") == MAIN_STAGE and c["production"] not in ms:
            q = ctx.get(c["ticket_url"], max_age_h=24)
            ms[c["production"]] = main_stage_lineup(q.body) if q.ok else ([], set())
    prices = {}
    if cfg.get("per_performance"):
        for c in cells:
            q = ctx.get(c["ticket_url"], max_age_h=12)
            if q.ok:
                prices[c["ticket_url"]] = parse_price(q.body)
                if c["production"] not in prods or not prods[c["production"]][0]:
                    prods[c["production"]] = parse_lineup(q.body)
    return items_for(cells, prods, p.url, p.fetched_at, prices, ms)
