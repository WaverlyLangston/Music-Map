"""Sony Hall-style WordPress theme (agency 'p13'; sonyhall.com/shows/) — genre round 2026-12-23.

The shows page lists the first `data-ppp` shows as li.show-group (data-eid, title link, <time datetime>, a 'DOORS
6:30pm | SHOW 8:00pm' line, a ticket link); the rest come from admin-ajax action `p13_shows_ajax` (ppp, offset,
venues, buyTix, filters, currentMonth) as more <li> HTML, until the answer is 'all done'.
Config: `shows_url`. Paging stops past the window's end or after `max_pages` (default 30).
v2 (checker, 2026-12-23): Fever (feverup.com) ticket links kept; event links made absolute; opt-in `detail: true`
reads each show page: one row per performance block (span.day + span.tod + its buy link), so 'MULTIPLE SHOW TIMES'
and 'Feb 18 - 19' shows get every date and time; the lineup from ul.attractions h2; the lowest '$' price in the
show text (not a '$20 Minimum' or a fee); the age line ('All Ages for Entry', '18+', '21+').
"""
from __future__ import annotations

import html as _html
import re
from datetime import date as _date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..extract import WINDOW_END, WINDOW_START

VERSION = 2


def _plat(u):
    if not u:
        return None
    for k in ("ticketmaster", "feverup", "ticketweb", "axs", "eventbrite", "dice"):
        if k in u:
            return "fever" if k == "feverup" else k
    return None


MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def parse_show_page(html: str, base: dict) -> list[dict]:
    """One row per performance block on a show page; [] when the page has none (the list row is kept then)."""
    soup = BeautifulSoup(html, "lxml")
    y0, m0 = int(base["date"][:4]), int(base["date"][5:7])
    perfs = [h.get_text(" ", strip=True) for h in soup.select("ul.attractions h2")]
    text = soup.get_text(" ", strip=True)
    prices = [float(m.group(1).replace(",", "")) for m in
              re.finditer(r"\$\s?(\d[\d,]*(?:\.\d\d)?)(?![\d,.])(?!\s*(?:minimum|min\b|fee|service|per person))", text, re.I)
              if not re.search(r"minimum|fee", text[max(0, m.start() - 25):m.start()], re.I)]
    am = re.search(r"\ball ages\b|\b(1[68]|21)\s*\+|\b(1[68]|21) and (?:over|older)\b", text, re.I)
    age = None if not am else ("all ages" if "all" in am.group(0).lower() else (am.group(1) or am.group(2)) + "+")
    rows, seen = [], set()
    for dd in soup.select(".date-display"):
        day = dd.select_one(".day")
        tod = dd.select_one(".tod")
        if not (day and tod):
            continue
        dm = re.match(r"([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})", day.get_text(" ", strip=True))
        if not dm or dm.group(1).lower() not in MON:
            continue
        mo = MON[dm.group(1).lower()]
        yr = y0 + (1 if mo < m0 - 6 else (-1 if mo > m0 + 6 else 0))
        todt = tod.get_text(" ", strip=True)
        sm = re.search(r"show\s*(\d{1,2}(?::\d\d)?\s*[ap]m)", todt, re.I)
        dr = re.search(r"doors\s*(\d{1,2}(?::\d\d)?\s*[ap]m)", todt, re.I)
        box = dd.find_next(class_="tickets-desktop")
        a = box.select_one("a[href]") if box else None
        tix = a["href"] if a else None
        d = _date(yr, mo, int(dm.group(2))).isoformat()
        k = (d, sm.group(1) if sm else None)
        if k in seen:
            continue
        seen.add(k)
        rows.append({**base, "date": d, "time_text": k[1], "doors_text": dr.group(1) if dr else None,
                     "ticket_url": tix or base.get("ticket_url"), "ticket_platform": _plat(tix or base.get("ticket_url")),
                     "date_raw": day.get_text(" ", strip=True)})
    if not rows:
        rows = [dict(base)]
    for r in rows:
        r["performers"] = [{"name": n, "name_basis": "page_lineup", "role": "headliner" if i == 0 else "support"}
                           for i, n in enumerate(perfs)]
        r["price_min"] = min(prices) if prices else None
        r["price_text"] = f"${min(prices):.2f}" if prices else None
        r["age_text"] = age
    return rows


def parse_items(fragment: str, page_url: str, fetched_at: str | None) -> list[dict]:
    soup = BeautifulSoup(fragment, "lxml")
    out = []
    for li in soup.select("li.show-group"):
        a = li.select_one(".listing-title a[href]")
        t = li.select_one("time[datetime]")
        if not (a and t):
            continue
        tod = li.select_one(".tod")
        todt = tod.get_text(" ", strip=True) if tod else ""
        dm = re.search(r"doors\s*(\d{1,2}(?::\d\d)?\s*[ap]m)", todt, re.I)
        sm = re.search(r"show\s*(\d{1,2}(?::\d\d)?\s*[ap]m)", todt, re.I)
        tix = next((x["href"] for x in li.select("a[href]") if re.search(r"ticketmaster|ticketweb|axs|eventbrite|dice\.fm|feverup", x["href"])), None)
        status = li.get_text(" ", strip=True)
        out.append({"title": _html.unescape(a.get_text(" ", strip=True)), "date": t["datetime"][:10],
                    "time_text": sm.group(1) if sm else None, "doors_text": dm.group(1) if dm else None,
                    "event_url": urljoin(page_url, a["href"]), "ticket_url": tix,
                    "ticket_platform": _plat(tix),
                    "source_event_id": li.get("data-eid"),
                    "status_text": "sold out" if re.search(r"\bsold\s*out\b", status, re.I) else
                                   ("cancelled" if re.search(r"\bcancel", status, re.I) else
                                    ("postponed" if re.search(r"\bpostponed\b", status, re.I) else None)),
                    "source_url": page_url, "fetched_at": fetched_at, "date_raw": t.get_text(" ", strip=True)})
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    url = cfg.get("shows_url") or "https://sonyhall.com/shows/"
    p = ctx.get(url)
    if not p.ok:
        ctx.stats["errors"].append(f"p13_shows: {p.status} {url}")
        return []
    items = parse_items(p.body, p.url, p.fetched_at)
    soup = BeautifulSoup(p.body, "lxml")
    ul = soup.select_one("ul.the-shows")
    if not ul:
        ctx.stats["errors"].append("p13_shows: no ul.the-shows")
        return items
    ppp = int(ul.get("data-ppp") or 10)
    ajax = re.search(r'"ajaxurl":"([^"]+admin-ajax\.php)"', p.body)
    ajax = ajax.group(1).replace("\\/", "/") if ajax else url.split("/shows")[0] + "/wp-admin/admin-ajax.php"
    lt = soup.select_one("input#shows-list-type")
    bt = soup.select_one("input#buy-tickets-verbiage")
    cm = soup.select_one("input#current-month")
    month = cm.get("value") if cm else ""
    for j in range(1, int(cfg.get("max_pages", 30)) + 1):
        if items and max(i["date"] for i in items) > WINDOW_END.isoformat():
            break
        r = ctx.post_form(ajax, {"action": "p13_shows_ajax", "ppp": ppp, "offset": j * ppp,
                                 "venues": ul.get("data-venues") or "", "buyTix": bt.get("value") if bt else "",
                                 "filters[type]": lt.get("value") if lt else "regular",
                                 "filters[start]": (lt.get("data-start") if lt else "") or "",
                                 "filters[end]": (lt.get("data-end") if lt else "") or "", "currentMonth": month})
        body = (r.body or "").strip() if r.ok else ""
        if not body or body == "all done":
            break
        got = parse_items(body, url, r.fetched_at)
        if not got:
            break
        items += got
        gm = re.findall(r"class=.group-month.[^>]*value=.([A-Za-z]+ \d{4})", body)
        month = gm[-1] if gm else month
    if cfg.get("detail"):
        full = []
        for it in items:
            if not (WINDOW_START.isoformat() <= it["date"] <= WINDOW_END.isoformat()):
                full.append(it)
                continue
            q = ctx.get(it["event_url"])
            full += parse_show_page(q.body, it) if q.ok else [it]
        items = full
    seen, out = set(), []
    for it in items:
        k = (it["source_event_id"], it["date"], it["time_text"])
        if k not in seen:
            seen.add(k)
            out.append(it)
    return out
