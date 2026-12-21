"""Calendar cards on a WordPress theme (`wp_cards`), then each event's own page for the fields the calendar lacks —
written for 54 Below (side work, vet-venue-map-work, 2026-12-21; not used by any other venue).

config: everything `wp_cards` takes, plus
  event_page.showtimes: CSS of the showtime links on the event page ("Mon, Jan 4 :7:00 pm / 5:30 pm", legend
                        "show / doors open"); the link whose href equals the card's ticket link gives that night's doors
  event_page.pricing:   CSS of the pricing lines; the first line that starts with "$" is the price ("$36 (includes $3 in
                        fees) – $80 (includes $10 in fees)": the "(includes …)" notes are not prices); a line with
                        "Minimum" is the purchase minimum
  event_page.artists:   CSS of each featured artist block; event_page.artist_name: CSS of the name inside it (a block
                        without one gives the first link's text, "Name Role" written as a line). A block whose text says
                        "(Jan 4 only)" counts only on that date. v2: a block whose role (h5.role, or the words after the
                        name) is only producer, director, writer or the like is not a performer; a double bill's pricing
                        is read from the group labelled with that night's start ("9:30pm:").
Each event page is fetched once, however many nights it has.
"""
from __future__ import annotations

import calendar
import re
from datetime import date

from bs4 import BeautifulSoup

from .. import adapters as AD
from . import wp_cards

VERSION = 3
_MON = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}
_ONLY = re.compile(r"\(\s*([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?:\s*(?:&|and|,)\s*(\d{1,2}))*\s+only\s*\)", re.I)


_NONPERF = re.compile(r"\b(?:prod\w*|dir\w*|writer|written|author|book|lyric\w*|playwright|creator|designer|choreograph\w*)\b", re.I)
_PERF = re.compile(r"\b(?:emcee|host|perform\w*|vocal\w*|sing\w*|actor|piano|pianist|guitar\w*|bass|drums?|music direct\w*|musician|band)\b", re.I)


def _hhmm(t: str) -> str | None:
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m", t or "", re.I)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return f"{h:02d}:{int(m.group(2) or 0):02d}"


def _money(s: str) -> list[float]:
    s = re.sub(r"\(\s*includes[^)]*\)", " ", s, flags=re.I)
    return [float(v.replace(",", "")) for v in re.findall(r"\$\s?(\d[\d,]*(?:\.\d\d)?)", s)]


def _only_dates(text: str, year: int) -> set[date] | None:
    m = _ONLY.search(text or "")
    if not m or m.group(1).lower()[:3] not in _MON:
        return None
    mo = _MON[m.group(1).lower()[:3]]
    days = [int(d) for d in re.findall(r"\d{1,2}", m.group(0))]
    return {date(year, mo, d) for d in days if 1 <= d <= 31}


def page_fields(html: str, it: dict, pg: dict) -> dict:
    soup = BeautifulSoup(html, "lxml")
    out: dict = {}
    tk = (it.get("ticket_url") or "").strip()
    for a in soup.select(pg.get("showtimes") or "ul.showtimes li a"):
        if tk and (a.get("href") or "").strip() == tk:
            m = re.search(r"(\d{1,2}:\d{2}\s*[ap]\.?m\.?)\s*/\s*(\d{1,2}:\d{2}\s*[ap]\.?m\.?)", a.get_text(" ", strip=True), re.I)
            if m:
                out["doors_text"] = m.group(2)
            break
    lines = [li.get_text(" ", strip=True) for li in soup.select(pg.get("pricing") or "div.pricing li")]
    box = soup.select_one(pg.get("pricing_box") or "div.pricing")
    if box is not None and it.get("start_hhmm"):
        groups, cur = {}, None
        for el in box.find_all(["p", "ul"], recursive=False):
            if el.name == "p":
                cur = _hhmm(el.get_text(" ", strip=True))
            elif cur:
                groups[cur] = [li.get_text(" ", strip=True) for li in el.find_all("li")]
        if groups.get(it["start_hhmm"]):
            tail = [x for x in lines if re.search(r"\bminimum\b", x, re.I)]
            lines = groups[it["start_hhmm"]] + [x for x in tail if x not in groups[it["start_hhmm"]]]
    main = next((x for x in lines if x.startswith("$")), None)
    if main:   # one <li> can hold the whole list (VIP, premiums, box-office note, minimum): keep the first price only
        main = re.split(r"\s(?=VIP\b|Premiums?\b|Prices shown|Additional\b|Order Fees|\$\d+(?:\.\d\d)? Food)", main)[0]
    if not any(re.search(r"\bminimum\b", x, re.I) for x in lines):
        m = re.search(r"\$\d+(?:\.\d\d)?\s+Food\s*(?:&|and)\s*Beverage Minimum", " ".join(lines), re.I)
        if m:
            lines = lines + [m.group(0)]
    if main and _money(main):
        v = _money(main)
        out.update(price_min=min(v), price_max=max(v), currency="USD", price_text=main)
    elif any(re.fullmatch(r"free(?: admission)?\.?", x, re.I) for x in lines):
        out.update(free=True, price_text="Free")
    mn = next((x for x in lines if re.search(r"\bminimum\b", x, re.I)), None)
    if mn:
        m = re.search(r"\$\d+(?:\.\d\d)?\s+[^$]{0,40}?\bminimum\b", mn, re.I)
        out["minimum_text"] = m.group(0) if m else mn
    d = it.get("date")
    try:
        day = date.fromisoformat(str(d)[:10])
    except ValueError:
        day = None
    perfs = []
    for blk in soup.select(pg.get("artists") or "div.featured-artists .artist"):
        nm = blk.select_one(pg.get("artist_name") or "h4")
        role = ""
        if nm is None:                      # "no-headshot" card: <p><a>Name</a> Role</p>
            nm = blk.find("a")
            role = blk.get_text(" ", strip=True)[len(nm.get_text(" ", strip=True)):] if nm else ""
        rl = blk.select_one("h5.role")
        role = (rl.get_text(" ", strip=True) if rl else role).strip()
        if role and _NONPERF.search(role) and not _PERF.search(role):
            continue
        name = re.sub(r"\s+", " ", (nm.get_text(" ", strip=True) if nm else "")).strip()
        name = _ONLY.sub("", name).strip(" ,;")
        if not name:
            continue
        only = _only_dates(blk.get_text(" ", strip=True), day.year) if day else None
        if only is not None and day not in only:
            continue
        perfs.append({"name": name, "role": "headliner"})
    if perfs:
        out["performers"] = perfs
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items = wp_cards.collect(ctx, cfg)
    pg = cfg.get("event_page") or {}
    pages: dict[str, str | None] = {}
    for it in items:
        url = it.get("event_url")
        if not url or not AD.in_window_guess(it):
            continue
        if url not in pages:
            p = ctx.get(url)
            pages[url] = p.body if p.ok else None
        if pages[url]:
            hm = _hhmm(it.get("time_text") or "") or (str(it.get("start") or "")[11:16] or None)
            for k, v in page_fields(pages[url], {**it, "start_hhmm": hm}, pg).items():
                if v and not it.get(k):
                    it[k] = v
    return items
