"""Sony Hall-style WordPress theme (agency 'p13'; sonyhall.com/shows/) — genre round 2026-12-23.

The shows page lists the first `data-ppp` shows as li.show-group (data-eid, title link, <time datetime>, a 'DOORS
6:30pm | SHOW 8:00pm' line, a ticket link); the rest come from admin-ajax action `p13_shows_ajax` (ppp, offset,
venues, buyTix, filters, currentMonth) as more <li> HTML, until the answer is 'all done'.
Config: `shows_url`. Paging stops past the window's end or after `max_pages` (default 30).
"""
from __future__ import annotations

import html as _html
import re

from bs4 import BeautifulSoup

from ..extract import WINDOW_END

VERSION = 1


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
        tix = next((x["href"] for x in li.select("a[href]") if re.search(r"ticketmaster|ticketweb|axs|eventbrite|dice\.fm", x["href"])), None)
        status = li.get_text(" ", strip=True)
        out.append({"title": _html.unescape(a.get_text(" ", strip=True)), "date": t["datetime"][:10],
                    "time_text": sm.group(1) if sm else None, "doors_text": dm.group(1) if dm else None,
                    "event_url": a["href"], "ticket_url": tix,
                    "ticket_platform": "ticketmaster" if tix and "ticketmaster" in tix else None,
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
    seen, out = set(), []
    for it in items:
        k = (it["source_event_id"], it["date"], it["time_text"])
        if k not in seen:
            seen.add(k)
            out.append(it)
    return out
