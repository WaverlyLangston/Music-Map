"""The Pocket Jazz Club (thepocketnyc.com) — tier 4 (JSON-LD + ticket block).

`/calendar/` ("Simple Events" plugin) is server-rendered for the current month including past days: per day
(`.simple-events-calendar-month-mobile-events__mobile-day`, `time[datetime=YYYY-MM-DD]`) one article per set with
`time[datetime=HH:MM]` and the event-page link. Each event page (once per run) carries
  * JSON-LD: one Event per set *and ticket tier* (startDate with offset, offers.price); the page does not show
    these prices once a set is sold out or past, so they go to extras only;
  * the ticket block (upcoming sets only): per date `section[data-date]`, per set `.tpnyc-ticket-time-row`
    with tier options "VIP – $60.00 – Sold Out" — prices and sold-out state as shown.
Tickets are bought on the event page itself (WooCommerce), so ticket_url = the event page. The JSON-LD `performer`
just repeats the event name; performers come only from the `.tpnyc-event-musician` block some pages have (v2).
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..extract import parse_start, times_in
from ..settings import WINDOW_END, WINDOW_START

URL = "https://thepocketnyc.com/calendar/"


INSTR = (r"(?:(?:alto|tenor|baritone|bari|soprano|bass|lead|electric|acoustic|upright|double|steel|lap steel|backing)\s+)?"
         r"(?:sax(?:ophone)?|piano|keys|keyboards?|organ|bass|drums?|percussion|congas?|bongos|timbales|trumpet|"
         r"trombone|flute|clarinet|guitar|vocals?|voice|violin|viola|cello|vibes|vibraphone|harp|tuba|"
         r"flugelhorn|french horn|horn|accordion|harmonica|banjo|mandolin|turntables|dj|electronics|synths?|"
         r"cuatro|tres|bata|cajon|steelpan|musical director|md|conductor|leader|arranger)")
LINEUP_RX = re.compile(rf"^(?P<name>[A-Z\u00C0-\u024F](?:[^–—:,\-]|(?<=\w)-(?=\w)|,(?=\s*(?:jr|sr)\b)){{1,60}}?)\s*(?:[–—-]|,)\s*(?P<inst>{INSTR}(?:\s*(?:,|/|&|and)\s*{INSTR})*)\s*$",
                       re.I)
# v3: 'Vocals: Dominique Eade', 'Tenor and Clarinet: Nathan Nakadegawa-Lee'
ROLE_LINE_RX = re.compile(rf"^(?P<inst>(?:{INSTR}|tenor|alto|soprano|baritone)(?:\s*(?:,|/|&|and)\s*(?:{INSTR}|tenor|alto|soprano|baritone))*)"
                          r"\s*:\s*(?P<name>[A-Z\u00C0-\u024F][^:,]{2,40})$", re.I)
# v3: a night of short sets, one act a line: 'karrin allyson 7:00 – 7:45'
SLOT_RX = re.compile(r"^(?P<name>[^\d:]{3,60}?)\s+(?P<t>\d{1,2}:\d\d)(?:\s*[–—-]\s*\d{1,2}:\d\d)?$")


def _as_printed(name: str, text: str) -> str:
    """The page prints some names in lower case and shows them in capitals; use the spelling of its prose."""
    for m in re.finditer(re.escape(name), text, re.I):
        if m.group(0) != m.group(0).lower():
            return m.group(0)
    return name.title() if name == name.lower() else name


def slot_lineup(lines: list[str], text: str) -> list[dict]:
    """Acts of a multi-act night listed with their set times (at least 3 lines), each a headliner of its own set."""
    got = [m for m in (SLOT_RX.match(x) for x in lines) if m]
    if len(got) < 3:
        return []
    return [{"name": _as_printed(re.sub(r"\s+jam session$", "", m.group("name").strip(), flags=re.I), text),
             "instrument": None, "links": None, "slot": m.group("t")} for m in got]


def _txt(el) -> str:
    return re.sub(r"[\s\xa0]+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_calendar(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for day in soup.select(".simple-events-calendar-month-mobile-events__mobile-day"):
        t = day.select_one("time[datetime]")
        try:
            d = date.fromisoformat(t["datetime"])
        except (TypeError, ValueError, KeyError):
            continue
        for art in day.select("article.simple-events-calendar-month__calendar-event"):
            a = art.select_one("a.simple-events-calendar-month__calendar-event-title-link[href]")
            tm = art.select_one(".simple-events-calendar-month__calendar-event-datetime time")
            if not a:
                continue
            hhmm = tm.get("datetime") if tm is not None and re.fullmatch(r"\d{2}:\d{2}", tm.get("datetime") or "") else None
            key = (d, hhmm, a["href"].split("?")[0])
            if key in seen:
                continue
            seen.add(key)
            out.append({"date": d, "time": hhmm, "time_text": _txt(art.select_one(
                ".simple-events-calendar-month__calendar-event-datetime")), "title": a.get("title") or _txt(a),
                "url": a["href"].split("?")[0], "cal_url": a["href"]})
    return out


def block_attributes(html: str) -> dict:
    """The calendar block's settings, as the page's own script sends them back (`const attributes = {...}`)."""
    i = (html or "").find("const attributes = ")
    if i < 0:
        return {}
    try:
        return json.JSONDecoder().raw_decode(html[i + len("const attributes = "):])[0]
    except json.JSONDecodeError:
        return {}


def months(ctx, page) -> list[dict]:
    """Sets of every month in the window. The page itself shows the current month; its 'Next month' arrow posts the
    month's first day to /wp-json/simple-events/calendar and gets that month's grid as HTML (2026-12-16)."""
    from ...window import months as window_months
    from ..plat._util import post_json
    nonce = re.search(r'createNonceMiddleware\(\s*"([0-9a-f]+)"', page.body or "")
    cal = parse_calendar(page.body)
    shown = re.search(r'simple-events-top-bar__today-button[^>]*data-date="(\d{4}-\d\d)', page.body or "")
    for y, m in window_months():
        if shown and shown.group(1) == f"{y}-{m:02d}":
            continue
        j, _ = post_json(ctx, urljoin(page.url, "/wp-json/simple-events/calendar"),
                         {"date": f"{y}-{m:02d}-01", "attributes": block_attributes(page.body)},
                         headers={"X-WP-Nonce": nonce.group(1)} if nonce else None)
        if not isinstance(j, dict):
            continue
        got = parse_calendar(j.get("html") or "")
        ctx.stats.setdefault("notes", []).append(f"pocket {y}-{m:02d}: {len(got)} sets in the month grid")
        cal += got
    # a month grid also shows its neighbours' edge days: one row per date, time and event
    return list({(c["date"], c["time"], c["url"]): c for c in cal}.values())


def parse_event(html: str) -> dict:
    """-> {"ld": {(date, 'HH:MM'): [prices]}, "rows": {(date, 'HH:MM'): {prices, sold_out, text}}, title, description}"""
    soup = BeautifulSoup(html, "lxml")
    ld = defaultdict(list)
    title, desc, status = None, None, {}
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            j = json.loads(s.string or "")
        except json.JSONDecodeError:
            continue
        for e in (j if isinstance(j, list) else j.get("@graph", [j])):
            if not isinstance(e, dict) or e.get("@type") not in ("Event", "MusicEvent"):
                continue
            d, hhmm = parse_start(e.get("startDate"))
            if d is None:
                continue
            title = title or e.get("name")
            desc = desc or e.get("description")
            status[(d, hhmm)] = e.get("eventStatus")
            o = e.get("offers") or {}
            for oo in (o if isinstance(o, list) else [o]):
                try:
                    ld[(d, hhmm)].append(float(oo.get("price")))
                except (TypeError, ValueError):
                    pass
    rows = {}
    for sec in soup.select("section.tpnyc-ticket-date-group[data-date]"):
        try:
            d = date.fromisoformat(sec["data-date"])
        except ValueError:
            continue
        for row in sec.select(".tpnyc-ticket-time-row"):
            hhmm = (times_in(row.get("data-time") or _txt(row.select_one(".tpnyc-ticket-time-label"))) or [None])[0]
            opts = [_txt(o) for o in row.select("option") if o.get("value")]
            prices = [float(x) for o in opts for x in re.findall(r"\$\s?(\d+(?:\.\d\d)?)", o)]
            rtxt = _txt(row)
            sold = (bool(opts) and all(re.search(r"sold\s*out", o, re.I) for o in opts)) or (
                not opts and bool(re.search(r"sold\s*out", rtxt, re.I)))
            rows[(d, hhmm)] = {"prices": prices, "sold_out": sold, "text": "; ".join(opts) or rtxt}
    # musician block (some pages): name, credit (instrument), icon links, in listed order (v2)
    musicians = []
    for m in soup.select(".tpnyc-event-musician"):
        n = _txt(m.select_one(".tpnyc-event-musician__name"))
        if not n:
            continue
        links = {}
        for a in m.select("a[href]"):
            h = a["href"]
            k = next((k for k in ("instagram", "facebook", "spotify", "youtube", "bandcamp", "soundcloud", "tiktok")
                      if k in h), "website")
            links.setdefault(k, h)
        musicians.append({"name": re.sub(r"\s*[–—-]\s*$", "", n), "instrument":
                          _txt(m.select_one(".tpnyc-event-musician__credit")) or None, "links": links or None})
    # v3: the act's Spotify / YouTube / Bandcamp / SoundCloud embeds lower on the page (event-embeds block)
    embeds = {}
    for f in soup.select(".wp-block-thepocketnyc-event-embeds iframe[src], .wp-block-thepocketnyc-event-embeds a[href]"):
        u = f.get("src") or f.get("href") or ""
        m = re.search(r"open\.spotify\.com/embed/(artist|album|track|playlist)/(\w+)", u)
        if m:
            embeds.setdefault("spotify", f"https://open.spotify.com/{m.group(1)}/{m.group(2)}")
            continue
        m = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]{6,})", u)
        if m:
            embeds.setdefault("youtube", f"https://www.youtube.com/watch?v={m.group(1)}")
            continue
        for k in ("bandcamp", "soundcloud"):
            if k in u:
                embeds.setdefault(k, u)
    # v4: the lineup most pages give as plain paragraph lines "Name – instrument" in the post content (no musician
    # block). Only lines whose right side is a short instrument credit count.
    if not musicians:
        content = soup.select_one(".wp-block-post-content, .entry-content")
        lines = []
        for p in (content.select("p") if content else []):
            for br in p.select("br"):
                br.replace_with("\x00")          # a line break, unlike the line wraps inside the page's source
            lines += [re.sub(r"[\s\xa0]+", " ", x).strip() for x in p.get_text("").split("\x00")]
        musicians = slot_lineup(lines, " ".join(lines))
        for rx in ([] if musicians else (LINEUP_RX, ROLE_LINE_RX)):
            for line in lines:
                m = rx.match(line)
                if m and m.group("name").lower() not in {x["name"].lower() for x in musicians}:
                    musicians.append({"name": m.group("name").strip(), "instrument": m.group("inst").strip(),
                                      "links": None})
    page_text = re.sub(r"[\s\xa0]+", " ", soup.get_text(" "))
    from ..extract import purchase_minimum_of
    minimum = purchase_minimum_of(page_text)[0]
    doors = {}
    for t1, t2 in re.findall(r"doors for (\d{1,2}(?::\d\d)?\s*(?:[ap]m)?) (?:are|is) at (\d{1,2}(?::\d\d)?\s*(?:[ap]m)?)",
                             soup.get_text(" "), re.I):
        a, b = times_in(t1 + ("" if re.search("[ap]m", t1, re.I) else "pm")), \
            times_in(t2 + ("" if re.search("[ap]m", t2, re.I) else "pm"))
        if a and b:
            doors[a[0]] = b[0]
    # v3: "**Doors are at 8:30pm and 11:30pm for these shows**": one time per set of the night, in order
    m = re.search(r"doors are at ((?:\d{1,2}(?::\d\d)?\s*[ap]m(?:,|\s|and|&)*)+)for these shows", page_text, re.I)
    doors_list = [(times_in(x) or [None])[0] for x in re.findall(r"\d{1,2}(?::\d\d)?\s*[ap]m", m.group(1), re.I)] if m else []
    return {"doors_list": doors_list, "ld": dict(ld), "rows": rows, "title": title, "description": desc, "status": status,
            "musicians": musicians, "minimum": minimum, "doors": doors, "embeds": embeds}


def _with_embeds(perfs: list[dict], embeds: dict) -> list[dict]:
    """The page's Spotify/YouTube embed belongs to the act: attached to the single headliner (or a lone performer);
    otherwise it stays in extras.act_links only."""
    heads = [p for p in perfs if p["role"] == "headliner"] or (perfs if len(perfs) == 1 else [])
    if embeds and len(heads) == 1:
        heads[0]["links"] = {**(heads[0].get("links") or {}), **{k: v for k, v in embeds.items()
                                                                 if k not in (heads[0].get("links") or {})}}
    return perfs


def _perfs(title: str, musicians: list[dict], spec: dict | None) -> list[dict]:
    """Lineup names that appear in the title are headliners, the rest band (sidemen). When no lineup name is in the
    title, the act named by the title (config title_performers, checker-verified) is the headliner (a group)."""
    from ..extract import name_in, title_split
    if musicians and all(m.get("slot") for m in musicians):
        return [{**{k: v for k, v in m.items() if k != "slot"}, "role": "headliner", "name_basis": "lineup"} for m in musicians]
    # v3: 'CEG Presents Dezron Douglas …': the presenter is not on stage
    title = re.sub(r"^.{2,40}?\bpresents:?\s+(?=\S)", "", title, flags=re.I) if musicians else title
    # v3: 'GRAMMY Nominees …: The Baylor Project': the lineup says which side of the colon is the act
    before, _, after = title.partition(": ")
    if after and any(name_in(m["name"], after) for m in musicians) and not any(name_in(m["name"], before) for m in musicians):
        title = after
    split = title_split(title, spec)
    heads = [p["name"] for p in split if p["role"] == "headliner"]
    sups = [p["name"] for p in split if p["role"] == "support"]
    t2 = re.split(r"\b(?:featuring|feat\.?)\s", title, maxsplit=1, flags=re.I)
    if musicians and len(t2) == 2:         # 'A & Kinship featuring B, C': the guests do not lead
        heads = [h for h in (re.split(r"\b(?:featuring|feat\.?)\s", h, flags=re.I)[0].strip() for h in heads)
                 if h.lower() in t2[0].lower()]
    lead = re.split(r"\b(?:with|w/|feat\.?|featuring)\b|special guests?", title, flags=re.I)[0]
    group_head = any(re.search(r"\b(?:trio|quartet|quintet|sextet|band|orchestra|ensemble|collective)\b", h, re.I)
                     for h in heads)

    def role(m):
        # v5: roles follow the title's structure — names before 'with' / 'special guests' lead; names after it are
        # guests (support), or band when the lead is a named group they belong to ('X Trio with A and B')
        if any(name_in(m["name"], h) for h in heads) or (not split and name_in(m["name"], lead)):
            return "headliner"
        if any(name_in(m["name"], x) for x in sups) or name_in(m["name"], title):
            return "band" if group_head and m.get("instrument") else "support"
        return "band"
    out = [{**m, "role": role(m), "name_basis": "lineup"} for m in musicians]
    if not any(p["role"] == "headliner" for p in out):
        heads = [{**h, "group": True} if musicians else h for h in title_split(title, spec)]
        out = heads + out
    return out


def items_for(cal: list[dict], pages: dict[str, dict], src: str, fetched_at: str | None,
              spec: dict | None = None) -> list[dict]:
    items = []
    nights = defaultdict(list)
    for c in cal:
        if c["time"]:
            nights[(c["url"], c["date"])].append(c["time"])
    for c in cal:
        ev = pages.get(c["url"]) or {}
        dl, ts = ev.get("doors_list") or [], sorted(set(nights[(c["url"], c["date"])]))
        own_doors = dict(zip(ts, dl)) if len(ts) == len(dl) else {}
        k = (c["date"], c["time"])
        row = (ev.get("rows") or {}).get(k)
        prices = (row or {}).get("prices") or []      # JSON-LD prices are not shown on the page: extras only
        ldp = (ev.get("ld") or {}).get(k) or []
        sold = bool(row and row["sold_out"])
        st = (ev.get("status") or {}).get(k) or ""
        items.append({
            "title": c["title"], "date": c["date"].isoformat(),
            "start": f"{c['date'].isoformat()}T{c['time']}:00" if c["time"] else None, "time_text": c["time_text"],
            "event_url": c["url"], "ticket_url": c["url"], "ticket_platform": "venue",
            "source_event_id": f"{c['url'].rstrip('/').rsplit('/', 1)[-1]}#{c['date']}#{c['time'] or ''}",
            "price_min": min(prices) if prices else None, "price_max": max(prices) if prices else None,
            "currency": "USD" if prices else None, "price_text": (row or {}).get("text") if row and prices else None,
            "status_text": "sold out" if sold else (st if "cancel" in st.lower() or "postpon" in st.lower() else None),
            "description": ev.get("description"), "source_url": src, "fetched_at": fetched_at,
            "performers": _with_embeds(_perfs(c["title"], ev.get("musicians") or [], spec), ev.get("embeds") or {}),
            "minimum_text": ev.get("minimum"),
            "billing_rule": False,
            "doors_text": own_doors.get(c["time"]) or (ev.get("doors") or {}).get(c["time"]),
            "extras": {k: v for k, v in {"jsonld_prices": sorted(set(ldp)) if ldp else None,
                                         "act_links": ev.get("embeds") or None}.items() if v} or None,
        })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("url", URL)
    p = ctx.get(url)
    if not p.ok:
        return []
    cal = [c for c in months(ctx, p) if WINDOW_START <= c["date"] <= WINDOW_END]
    pages = {}
    for u in dict.fromkeys(c["url"] for c in cal):
        q = ctx.get(u, max_age_h=12)
        if q.ok:
            pages[u] = parse_event(q.body)
    return items_for(cal, pages, p.url, p.fetched_at, cfg.get("title_performers"))
