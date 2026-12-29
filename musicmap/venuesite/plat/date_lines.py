"""Shows typed as text where a date line sits next to the title line — tier 2 helper for small custom venue sites,
written for the side-work custom-site drafts (sidework/custom, NOT VETTED). Unlike `text_lines`, the title can be the
line BEFORE the date line ("An Enchanted Christmas" / "Monday, December 14 — 7:30 PM").

config: urls; date_line: regex on one text line with a named group date (date text, any form dateutil reads) and an
        optional group time; title_offset: where the title line is relative to the date line (-1 = line before,
        default; 1 = line after); a second date line next to it (a second set) is stepped over; start_after / stop_at: regexes on lines that open and close the part to read;
        default_time_text: time used when the date line has none; time_offset: a line next to the date line that
        holds the time on its own ("7:30PM", "4:00PM & 6:00PM": the first time is read). Years: the window's unless the date text has one.
v2 (genre round, opt-in `card_rx`): the page is a list of cards (ISSUE Project Room's <article> nodes, Bronx Music
Hall's 'bmh-card' items); each card is read on its own, so its links and text stay with its show:
        card_rx          regex that starts a card (the body is split at each match)
        ticket_link_rx   regex on the card's hrefs; the first match is the ticket link (the site's purchase link)
        event_link_rx    regex on the card's hrefs; the first match is the event page
        doors_rx         regex on the card's text lines with a group 1 time ("Doors open at 6:30 pm")
        exclude_card_rx  regex on the card's text: the card is dropped (off-site shows, spoken word)
        detail_price_rx  regex read on the event page (one fetch per in-window card); group 1 is the price text
v3 (refresh 2026-12-28, opt-in): `near` (price, doors, link around the date line, _util.near_facts); `prefix_rx`: when the
        line above the title matches, it is the presenter and goes in front ("North/South Consonance: Robert Martin @ 75!");
        `detail_from_link`: {link_rx, price_rx, ticket_rx} read the show's own page once for its price and ticket link.
"""
from __future__ import annotations

import re

from ._util import html_lines, lines_links, near_facts

VERSION = 3


HREF_RX = re.compile(r"""href\s*=\s*["']([^"']+)["']""", re.I)


def _cards(ctx, cfg: dict, body: str, p) -> list[dict]:
    from urllib.parse import urljoin
    from ..adapters import in_window_guess
    out = []
    for chunk in re.split(f"(?={cfg['card_rx']})", body)[1:]:
        lines = html_lines(chunk)
        text = "\n".join(lines)
        if cfg.get("exclude_card_rx") and re.search(cfg["exclude_card_rx"], text, re.I):
            continue
        got = _parse(lines, {**cfg, "start_after": None, "stop_at": None}, p)
        if not got:
            continue
        hrefs = [urljoin(p.url, h) for h in HREF_RX.findall(chunk)]
        tk = next((h for h in hrefs if cfg.get("ticket_link_rx") and re.search(cfg["ticket_link_rx"], h, re.I)), None)
        ev = next((h for h in hrefs if cfg.get("event_link_rx") and re.search(cfg["event_link_rx"], h, re.I)), None)
        dm = next((re.search(cfg["doors_rx"], ln, re.I) for ln in lines
                   if cfg.get("doors_rx") and re.search(cfg["doors_rx"], ln, re.I)), None)
        for it in got[:1]:                       # one show per card
            if tk:
                it["ticket_url"] = tk
            if ev:
                it["event_url"] = ev
            if dm:
                it["doors_text"] = dm.group(1)
            if ev and cfg.get("detail_price_rx") and in_window_guess(it):
                q = ctx.get(ev, max_age_h=24)
                pm = re.search(cfg["detail_price_rx"], "\n".join(html_lines(q.body)), re.I) if q.ok else None
                if pm:
                    it["price_text"] = pm.group(1).strip()
            out.append(it)
    return out


def _parse(lines: list[str], cfg: dict, p, links: list | None = None) -> list[dict]:
    items = []
    off = int(cfg.get("title_offset", -1))
    on = not cfg.get("start_after")
    for i, ln in enumerate(lines):
        if not on:
            on = bool(re.search(cfg["start_after"], ln, re.I))
            continue
        if cfg.get("stop_at") and re.search(cfg["stop_at"], ln, re.I):
            break
        m = re.search(cfg["date_line"], ln, re.I)
        if not m:
            continue
        j = i + off                     # a show with two sets has two date lines: step over the other one
        while 0 <= j < len(lines) and re.search(cfg["date_line"], lines[j], re.I) and abs(j - i) < 4:
            j += -1 if off < 0 else 1
        if not 0 <= j < len(lines):
            continue
        title = lines[j].strip(" :–—-")
        if not title or re.search(cfg["date_line"], title, re.I):
            continue
        g = m.groupdict()
        tt = g.get("time")
        if not tt and cfg.get("time_offset") and 0 <= i + int(cfg["time_offset"]) < len(lines):
            tm = re.match(r"\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)", lines[i + int(cfg["time_offset"])], re.I)
            tt = tm.group(1) if tm else None
        if cfg.get("prefix_rx") and off < 0 and j >= 1 and re.search(cfg["prefix_rx"], lines[j - 1]):
            title = f"{lines[j - 1].strip(' :')}: {title}"
        it = {"title": title, "date": g["date"], "time_text": tt or cfg.get("default_time_text"),
              "source_url": p.url, "fetched_at": p.fetched_at}
        if links is not None:
            it.update(near_facts(lines, links, i, cfg["date_line"], cfg["near"], p.url))
        items.append(it)
    return items


def _detail(ctx, cfg: dict, items: list[dict]) -> None:
    from urllib.parse import urljoin
    from ..adapters import in_window_guess
    d = cfg["detail_from_link"]
    for it in items:
        if not it.get("event_url") or not in_window_guess(it):
            continue
        q = ctx.get(it["event_url"], max_age_h=24)
        if not q.ok:
            continue
        pr = [m.group(0).strip() for m in re.finditer(d["price_rx"], "\n".join(html_lines(q.body)), re.I)] if d.get("price_rx") else []
        if pr and not it.get("price_text"):
            it["price_text"] = "; ".join(dict.fromkeys(pr))
        # the page also carries the other shows' links (a footer list): take a ticket link only when it is the only one
        tk = list(dict.fromkeys(urljoin(q.url, h) for h in HREF_RX.findall(q.body) if re.search(d["ticket_rx"], h, re.I))) \
            if d.get("ticket_rx") else []
        if tk and (len(tk) == 1 or d.get("ticket_first")) and not it.get("ticket_url"):   # ticket_first: the page's own show comes first
            it["ticket_url"] = tk[0]
        elif len(tk) > 1:
            ctx.stats.setdefault("notes", []).append(f"date_lines: {len(tk)} ticket links on {it['event_url']}, none taken: {tk}")


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    for url in cfg.get("urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        body = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", "\n", p.body)
        if cfg.get("card_rx"):
            items += _cards(ctx, cfg, body, p)
        elif cfg.get("near"):
            lines, links = lines_links(p.body, p.url)
            items += _parse(lines, cfg, p, links)
        else:
            items += _parse(html_lines(body), cfg, p)
    if cfg.get("detail_from_link"):
        _detail(ctx, cfg, items)
    return items
