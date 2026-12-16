"""TicketWeb WordPress plugin, *list view* variant (Mercury East Presents: /mercurylounge/, /page/N/) — tier 2.

Some sites on the TicketWeb plugin use a calendar action other than `get_events_artist_calendar` (Mercury East:
`get_events_for_calendar`) whose venue filter is not reliable (it returned another room's shows), so this adapter reads
the venue's paginated list view instead, which is filtered to one room and lists, per show: title + event page
(`.tw-name a`), supporting acts (`.tw-attractions span`), date (`.tw-event-date`), the one time shown
(`.tw-event-time`, labelled "Doors: 6:00 pm" -> doors), room (`.tw-venue-name`) and the buy link.
Each event page (once per show, in window) adds: the "Artists" list (`.artist-list h4`, headliner first) and the
bracket line in the description "[Doors Open 6pm, $15 Advance, $20 Day of Show, 18+]" (price, age).
Config: `list_url`, optional `max_pages` (default 10), `keep_rooms` (room names to keep).
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..extract import name_in, parse_start
from ..settings import WINDOW_END, WINDOW_START

VERSION = 4   # v4: cancelled / postponed shows; the full bill from the title; v3: 2026-12-16: acts the page bills outside its artist list; a stated show time


def _txt(el) -> str:
    return re.sub(r"[\s\xa0]+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def button_status(text: str) -> str | None:
    """The ticket button's words and class ('Cancelled', tw_cancelled) -> status, None when tickets are simply on sale."""
    m = re.search(r"sold[\s_]*out|cancell?ed|postponed|rescheduled", text or "", re.I)
    return {"s": "sold out", "c": "cancelled", "p": "postponed", "r": "rescheduled"}[m.group(0)[0].lower()] if m else None


def title_bill(title: str, perfs: list[dict]) -> list[dict]:
    """'Two Headed Girl, Sky Castles, At Risk, Desk Job' with only Sky Castles and At Risk in the Artists list: the title
    is the full bill in billing order. Used when every listed act is one of the title's comma-separated names."""
    parts = [x.strip() for x in re.split(r",\s*(?!jr\b|sr\b)", title, flags=re.I) if x.strip()]
    fold = lambda x: re.sub(r"[^a-z0-9]+", "", x.lower())  # noqa: E731
    by = {fold(p["name"]): p for p in perfs}
    if ":" in title or len(parts) < 3 or len(parts) <= len(perfs) or not perfs or not set(by) <= {fold(x) for x in parts} \
            or not all(x[:1].isupper() or x[:1].isdigit() for x in parts):
        return perfs
    return [{**by.get(fold(x), {"name": x}), "role": "headliner" if i == 0 else "support"} for i, x in enumerate(parts)]


def parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for s in soup.select(".tw-section"):
        dt = _txt(s.select_one(".tw-event-date"))
        a = s.select_one(".tw-name a[href]")
        if not dt or not a:
            continue
        d, _ = parse_start(dt)
        if d is None:
            continue
        tm = _txt(s.select_one(".tw-event-time"))
        room = next((_txt(v) for v in s.select(".tw-venue-name") if "tw-venue-address" not in (v.get("class") or [])),
                    None)
        buy = s.select_one("a.tw-buy-tix-btn[href]")
        btxt = _txt(buy)
        out.append({"date": d, "date_raw": dt, "title": _txt(a), "event_url": a["href"],
                    "support": [_txt(x) for x in s.select(".tw-attractions span") if _txt(x)],
                    "time_label": tm, "room": room or None,
                    "ticket_url": buy["href"] if buy else None,
                    "status_text": button_status(btxt + " " + " ".join(buy.get("class") or []) if buy else ""),
                    "price_list": _txt(s.select_one(".tw-price")) or None})
    return out


def parse_event(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    artists = [_txt(h) for h in soup.select(".artist-list .artist-info-container h4") if _txt(h)]
    links = {}
    for h in soup.select(".artist-list .artist-info-container h4 a[href]"):
        links[_txt(h)] = h["href"]
    desc_el = soup.select_one(".tw-description")
    desc = _txt(desc_el)
    desc = re.sub(r"^ABOUT THIS EVENT\s*", "", desc, flags=re.I) or None
    br = re.search(r"\[([^\]]*(?:\$|doors|ages?|\d\+)[^\]]*)\]", desc or "", re.I)
    info = br.group(1) if br else None
    price = None
    if info:
        ps = [x.strip() for x in info.split(",") if "$" in x or re.search(r"\bfree\b", x, re.I)]
        price = ", ".join(ps) or None
    age = re.search(r"(all ages|ages?\s*\d{1,2}\+|\b\d{1,2}\+|\b(?:18|21) (?:and|&) (?:over|up))", info or "", re.I)
    doors = re.search(r"doors(?: open)?\s*(\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?)", info or "", re.I)
    return {"artists": artists, "links": links, "description": desc, "info": info, "price_text": price,
            "age_text": age.group(1) if age else None, "doors_text": doors.group(1) if doors else None}


def also_billed(title: str, desc: str | None, names: list[str]) -> list[str]:
    """Acts the page bills but leaves out of its Artists list: the line before the [info] bracket ('Jake Minch w/ Alix
    Page [Ages 16+ …'), the rest of a 'Label: A, B, C' title, and 'Featured Musicians Include: A (City) B (City)'."""
    out, desc = [], desc or ""
    head = desc.split("[")[0].strip()
    m = re.match(r"^(.{2,60}?)\s+w/\s*(.{2,60})$", head)
    if m and len(names) == 1 and name_in(names[0], m.group(1)):
        out += re.split(r",\s*|\s+&\s+", m.group(2))
    parts = [x.strip() for x in re.split(r",\s*", title.partition(": ")[2])]
    if len(parts) >= 3 and sum(any(name_in(n, x) for n in names) for x in parts) >= 2:
        out += parts
    plain = [x.strip() for x in re.split(r",\s*(?!jr\b|sr\b)", title, flags=re.I)]      # 'The Schwegs, Cenote'
    if ":" not in title and len(plain) >= 2 and any(n.lower() == plain[0].lower() for n in names) and all(x[:1].isupper() for x in plain):
        out += plain[1:]
    m = re.search(r"featured musicians include:\s*(.+)", desc, re.I)
    if m:
        out += [x.strip(" ,") for x in re.findall(r"([^()]+?)\s*\([^()]+\)", m.group(1).split(" with Additional")[0])]
    return [x.strip() for x in dict.fromkeys(out) if 2 <= len(x.strip()) <= 45 and not any(name_in(x, n) or name_in(n, x) for n in names)]


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg["list_url"].rstrip("/")
    keep = set(cfg.get("keep_rooms") or [])
    rows, srcs = [], {}
    for n in range(1, int(cfg.get("max_pages", 10)) + 1):
        url = base + "/" if n == 1 else f"{base}/page/{n}/"
        p = ctx.get(url)
        if not p.ok:
            break
        got = parse_list(p.body)
        if not got:
            break
        for g in got:
            g["source_url"], g["fetched_at"] = p.url, p.fetched_at
        rows += got
        if min(g["date"] for g in got) > WINDOW_END:
            break
    seen, items = set(), []
    for r in rows:
        if not (WINDOW_START <= r["date"] <= WINDOW_END) or (keep and r["room"] not in keep):
            continue
        k = (r["event_url"], r["date"])
        if k in seen:
            continue
        seen.add(k)
        ev = {}
        q = ctx.get(r["event_url"], max_age_h=24)
        if q.ok:
            ev = parse_event(q.body)
        label = r["time_label"] or ""
        is_doors = bool(re.match(r"\s*doors", label, re.I))
        names = ev.get("artists") or []
        perfs = [{"name": a, "role": "headliner" if i == 0 else "support",
                  "links": {"website": ev["links"][a]} if ev.get("links", {}).get(a) else None}
                 for i, a in enumerate(names)]
        # v2 (2026-12-16): the event page of the band "@" showed an unrelated act. When the list prints support acts and
        # the page's acts match nothing on the list, the list's own bill is used
        if names and r["support"] and not any(name_in(n, f"{r['title']} {' / '.join(r['support'])}") for n in names):
            perfs = [{"name": r["title"], "role": "headliner"}] + [{"name": x, "role": "support"} for x in r["support"]]
            ctx.stats.setdefault("notes", []).append(f"page acts {names} not on the list; list bill used: {r['title']}")
        perfs = title_bill(r["title"], perfs)
        more = also_billed(r["title"], ev.get("description"), [p["name"] for p in perfs])
        if more and re.search(r"featured musicians include", ev.get("description") or "", re.I):
            perfs = []                   # the 'artist' is the event's own title
        perfs += [{"name": x, "role": "support" if perfs else "headliner"} for x in more]
        starts = re.search(r"show starts (?:promptly )?at (\d{1,2}(?::\d\d)?\s*[ap]m)", ev.get("description") or "", re.I)
        m = re.search(r"/event/(?:[^/]+/)*?([0-9A-F]{16})|/(\d{6,})", r["ticket_url"] or "")
        items.append({
            "title": r["title"], "date": r["date"].isoformat(), "date_raw": r["date_raw"],
            "time_text": (starts.group(1) if starts else None) if is_doors else label or None,
            "doors_text": label if is_doors else ev.get("doors_text"),
            "event_url": r["event_url"], "ticket_url": r["ticket_url"],
            "ticket_platform": ("ticketmaster" if "ticketmaster" in (r["ticket_url"] or "") else
                                "ticketweb" if "ticketweb" in (r["ticket_url"] or "") else None),
            "source_event_id": (m.group(1) or m.group(2)) if m else r["event_url"],
            "price_text": ev.get("price_text") or r["price_list"], "age_text": ev.get("age_text"),
            "performers": perfs, "billing_rule": False,
            "performers_text": r["title"] + (" with " + ", ".join(r["support"]) if r["support"] else ""),
            "status_text": r["status_text"], "description": ev.get("description"), "room": r["room"],
            "source_url": r["source_url"], "fetched_at": r["fetched_at"],
            "extras": {k: v for k, v in {"time_label": label or None, "info": ev.get("info")}.items() if v} or None,
        })
    return items
