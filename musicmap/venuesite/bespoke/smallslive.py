"""SmallsLIVE (Smalls, Mezzrow, Jazzcultural) — tier 4.

The site's calendar and its JSON (`/search/upcoming-ajax/`) sit under /search/, which robots.txt disallows. The
events sitemap (/sitemap-events.xml) lists every event page newest-first by show date, and event pages are allowed:
  1. read the sitemap; probe every `stride`-th event page from the top until a page dates before the window;
  2. fetch every event page between the last probe after the window and the first probe before it;
  3. one item per set: room, date, set times, per-set TicketWeb link, lineup "Name / Instrument" in listed order,
     doors line, subtitle (cover notes). The site shows no price (TicketWeb does).
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from bs4 import BeautifulSoup

from ..extract import times_in
from ..settings import WINDOW_END, WINDOW_START

BASE = "https://www.smallslive.com"
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}


def _txt(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def page_date(soup, today: date) -> date | None:
    for el in soup.select(".event-overlay-venue .title5, .event-date"):
        t = _txt(el)
        m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", t)
        if m:
            y = int(m.group(3))
            return date(y + 2000 if y < 100 else y, int(m.group(1)), int(m.group(2)))
        m = re.search(r"\b([A-Z][a-z]{2})\w*\.? (\d{1,2})\b", t)
        if m and m.group(1).lower() in MONTHS:
            mo, d = MONTHS[m.group(1).lower()], int(m.group(2))
            cands = [date(y, mo, d) for y in (today.year - 1, today.year, today.year + 1)]
            return min(cands, key=lambda c: abs((c - today).days))
    return None


def parse_event(html: str, url: str, fetched_at: str | None = None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    today = datetime.fromisoformat(fetched_at).date() if fetched_at else date.today()
    d = page_date(soup, today)
    if d is None:
        return []
    title = _txt(soup.select_one(".current-event.event-title.title1")) or _txt(soup.select_one(".event-info-title"))
    venue = _txt(soup.select_one(".event-venue")) or _txt(soup.select_one(".venue-subtitle"))
    room = re.sub(r"^live at\s+", "", venue, flags=re.I).strip() or None
    sets_text = _txt(soup.select_one(".event-sets")) or " ".join(_txt(s) for s in soup.select(".event-overlay-venue-set"))
    subtitle = _txt(soup.select_one(".event-subtitle"))
    doors_line = next((_txt(e) for e in soup.select(".current-event.event-title.title2") if "door" in _txt(e).lower()),
                      "")
    # price: a stated '$' line, or 'no cover / no music charge' for the audience (not '... for musicians')
    lines = [subtitle, title] + [_txt(e) for e in soup.select(".current-event.event-title.title2")]
    price_txt = next((x for x in lines if x and "$" in x and "musician" not in x.lower()), None)
    # 'no cover' only from the show's own subtitle, and only on a live (not archived) page: archived pages drop their
    # ticket links, so a ticketed set would look free (v3)
    archived = d < today
    if price_txt is None and not archived and re.search(r"\bno (?:cover|music) charge\b", subtitle or "", re.I) and \
            not re.search(r"\bfor musicians\b", subtitle or "", re.I):
        price_txt = "No cover"
    tickets = []
    for a in soup.select(".ticket-set a[href]"):
        lab = a.get("aria-label") or _txt(a)
        tickets.append((times_in(lab)[:1], a["href"], _txt(a)))
    perfs = []
    for a in soup.select(".event-band .artist-link"):
        t = _txt(a)
        name, _, inst = t.partition(" / ")
        if not name.strip() or re.fullmatch(r"(?i)\s*(tba|tbd|tbc|special guests?|guests?)\s*", name):
            continue
        from ..extract import name_in
        role = "headliner" if name_in(name.strip(), title) else "band"
        # round 2: the leader of a jam ('Jam Session Hosted By X', 'Jam in the Cafe with X') is its host
        jam_host = role == "headliner" and re.search(r"\bjam\b.*\b(?:hosted by|with)\b", title, re.I)
        perfs.append({"name": name.strip(), "role": role, **({"host": True} if jam_host else {}),
                      "instrument": inst.strip() or None,
                      "links": {"smallslive": BASE + a["href"]} if a.get("href") else None})
    if perfs and not any(p["role"] == "headliner" for p in perfs):
        perfs = [{**p, "role": "unknown"} for p in perfs]
    m = re.search(r"/events/(\d+)-", url)
    eid = m.group(1) if m else url
    is_range = bool(re.search(r"\d\s*(?:[ap]\.?m\.?)?\s*-\s*\d", sets_text, re.I)) and "&" not in sets_text
    times = times_in(sets_text)
    slots = [(times[0], times[1] if len(times) > 1 else None)] if is_range and times else [(t, None) for t in times]
    if not slots:
        slots = [(None, None)]
    items = []
    for i, (st, end) in enumerate(slots):
        tk = next((h for tt, h, _ in tickets if tt and st and tt[0] == st), None)
        if tk is None and len(tickets) == len(slots):
            tk = tickets[i][1]
        if tk is None and len(tickets) == 1 and len(slots) == 1:
            tk = tickets[0][1]
        tk_text = next((x for tt, h, x in tickets if h == tk), "")
        doors = None
        dm = re.search(r"(\d+)\s*minutes before", doors_line, re.I)
        if dm and st:
            hh, mm = map(int, st.split(":"))
            dd = datetime(2000, 1, 1, hh, mm) - timedelta(minutes=int(dm.group(1)))
            doors = dd.strftime("%I:%M %p")
        elif doors_line and i == 0:
            doors = doors_line
        def cal(t):   # the page date is the night: a 00:30 set is on the next calendar day
            return (d + timedelta(days=1)) if t and int(t[:2]) < 6 else d
        items.append({
            "title": title, "date": d.isoformat(),
            "start": f"{cal(st).isoformat()}T{st}:00" if st else None, "time_text": sets_text,
            "end": f"{cal(end).isoformat()}T{end}:00" if end else None,
            "doors_text": doors, "event_url": url, "ticket_url": tk,
            "ticket_platform": "ticketweb" if tk and "ticketweb" in tk else None,
            "source_event_id": f"{eid}" + (f"#set{i + 1}" if len(slots) > 1 else ""),
            "performers": perfs, "billing_rule": False,
            "performers_text": "; ".join(f"{p['name']} / {p.get('instrument') or ''}".rstrip(" /") for p in perfs) or None,
            "price_text": None if (price_txt == "No cover" and tk) else price_txt,
            "free": True if (price_txt == "No cover" and not tk) else None,     # a ticketed set is not free
            "status_text": "sold out" if re.search(r"sold\s*out", tk_text, re.I) else None,
            "room": room, "source_url": url, "fetched_at": fetched_at, "date_raw": None,
            "extras": {k: v for k, v in {"subtitle": subtitle or None, "doors_line": doors_line or None,
                                         "sets": len(slots), "set": i + 1 if len(slots) > 1 else None}.items() if v},
        })
    # the page is the night of the show; times after midnight already belong to it (extract applies the 6 am rule
    # to the start only, so a 23:55 jam stays on its date)
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    p = ctx.get(BASE + "/sitemap-events.xml", max_age_h=6)
    if not p.ok:
        return []
    locs = [re.sub(r"^https?://(?:https?://)?(?:www\.)?smallslive\.com/+", "/", u)
            for u in re.findall(r"<loc>([^<]+)</loc>", p.body)]
    locs = [BASE + u for u in locs if u.startswith("/events/")]
    stride = int(cfg.get("stride", 25))
    cache: dict[int, list[dict]] = {}

    def at(i):
        if i not in cache:
            q = ctx.get(locs[i], max_age_h=12)
            cache[i] = parse_event(q.body, locs[i], q.fetched_at) if q.ok else []
        return cache[i]

    def day(i):
        its = at(i)
        return date.fromisoformat(its[0]["date"][:10]) if its else None

    # walk the top of the sitemap in strides until a page dates before the window
    lo, hi, i = None, None, 0
    while i < min(len(locs), int(cfg.get("max_scan", 3000))):
        dd = day(i)
        if dd is not None and dd > WINDOW_END:
            lo = i
        if dd is not None and dd < WINDOW_START:
            hi = i
            break
        i += stride
    start = lo or 0
    end = hi if hi is not None else min(len(locs) - 1, i)
    items = []
    for j in range(start, end + 1):
        items += [it for it in at(j)]
    return items
