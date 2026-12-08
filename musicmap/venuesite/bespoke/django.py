"""The Django (thedjangonyc.com, Roxy Hotel cellar) — tier 4.

`/events/` is server-rendered from today to the end of the month: one `.js-grid-group[data-date]` per day, one
`article.event_card` per show with its title, set times (`.event__times span`, e.g. "10:15PM | 11:30PM", sometimes in
two `.event_card__time-pair` rows) and links to its event page and to Resy (table reservation; the site sells no
tickets). Each set time is one observation. "Closed for a Private Event" cards are not shows and are skipped.
The event page (fetched once per show) carries a "Lineup:" block ("Name - instrument" lines) in
`.event-details__copy--description`; performers come only from it. The site shows no price.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from ..extract import times_in
from ..settings import WINDOW_END, WINDOW_START

URL = "https://www.thedjangonyc.com/events/"
SKIP = re.compile(r"^\s*closed\b|private event", re.I)


def _txt(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_list(html: str, url: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for g in soup.select(".js-grid-group[data-date]"):
        try:
            d = date.fromisoformat(g["data-date"])
        except ValueError:
            continue
        for card in g.select("article.event_card"):
            title = _txt(card.select_one(".event__title"))
            if not title or SKIP.search(title):
                continue
            spans = [_txt(s) for s in card.select(".event__times span") if "time-divider" not in (s.get("class") or [])]
            times = []
            for s in spans:
                times += [t for t in times_in(s) if t not in times]
            links = {(_txt(a) or "").lower(): a["href"] for a in card.select(".event__ctas a[href]")}
            ev = links.get("details")
            out.append({"date": d, "title": title, "times": times, "time_text": " | ".join(spans),
                        "event_url": ev, "reserve_url": links.get("reserve")})
    return out


def parse_lineup(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    el = soup.select_one(".event-details__copy--description")
    if el is None:
        return []
    for br in el.find_all("br"):
        br.replace_with("\x00")
    lines = [re.sub(r"[\s\xa0]+", " ", x).strip() for x in el.get_text("").split("\x00")]
    try:
        i = next(k for k, x in enumerate(lines) if re.fullmatch(r"line\s*-?\s*up:?", x, re.I))
    except StopIteration:
        return []
    out = []
    for x in lines[i + 1:]:
        if not x:
            if out:
                break
            continue
        m = re.match(r"^(.+?)\s*[-–—]\s+(.+)$", x) or re.match(r"^(.+?)\s+[-–—](?=[A-Za-z])(.+)$", x)
        if not m or len(m.group(1).split()) > 5:
            break
        out.append({"name": m.group(1).strip(), "instrument": m.group(2).strip(), "role": "unknown"})
    return out


def items_for(cards: list[dict], lineups: dict[str, list[dict]], src: str, fetched_at: str | None) -> list[dict]:
    items = []
    for c in cards:
        perfs = lineups.get(c["event_url"] or "", [])
        if perfs and perfs[0]["name"].lower() in c["title"].lower():
            perfs = [{**p, "role": "headliner" if i == 0 else "band"} for i, p in enumerate(perfs)]
        slots = c["times"] or [None]
        slug = urlsplit(c["event_url"] or "").path.rstrip("/").rsplit("/", 1)[-1] or c["title"]
        for i, t in enumerate(slots):
            cal = c["date"] + timedelta(days=1) if t and int(t[:2]) < 6 else c["date"]
            items.append({
                "title": c["title"], "date": c["date"].isoformat(),
                "start": f"{cal.isoformat()}T{t}:00" if t else None, "time_text": c["time_text"],
                "event_url": c["event_url"], "ticket_url": c["reserve_url"],
                "ticket_platform": "resy" if c["reserve_url"] and "resy" in c["reserve_url"] else None,
                "source_event_id": f"{slug}#{c['date']}#{t or ''}",
                "performers": perfs, "billing_rule": False,
                "performers_text": "; ".join(f"{p['name']} - {p['instrument']}" for p in perfs) or None,
                "source_url": src, "fetched_at": fetched_at, "date_raw": c["date"].isoformat(),
                "extras": {"set": i + 1, "sets": len(slots)} if len(slots) > 1 else None,
            })
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("url", URL)
    p = ctx.get(url)
    if not p.ok:
        return []
    cards = [c for c in parse_list(p.body, p.url) if WINDOW_START <= c["date"] <= WINDOW_END]
    lineups = {}
    for u in dict.fromkeys(c["event_url"] for c in cards if c["event_url"]):
        q = ctx.get(u, max_age_h=24)
        if q.ok:
            lineups[u] = parse_lineup(q.body)
    return items_for(cards, lineups, p.url, p.fetched_at)
