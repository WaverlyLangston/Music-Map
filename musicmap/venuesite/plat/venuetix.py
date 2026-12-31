"""VenueTix (<venue>.venuetix.com) ticketing calendar — tier 2 reader. Side work (coverage-collectors, 2026-12-31),
NOT VETTED. First venue: The Green Room 42 (thegreenroom42.venuetix.com), which also sells its second room, Hudson
Local (Ink48 Hotel).

The site is a script-drawn app. Its home page loads every upcoming show in one call to the VenueTix client API,
`https://us-east1-venuetixprod.cloudfunctions.net/clientApi/client/calendar-and-carousel`. That API answers a plain
request with **403** and answers the venue's own page (which sends the page's Origin) with JSON. Two routes:

  route: render      (default) open the venue's page in headless Chromium, as a visitor does, and read the JSON the
                     page itself receives. Needs the Playwright step in the runner. No bot check is involved.
  route: api_origin  one direct GET sending the page's Origin/Referer headers. Lighter, but it is a request the API
                     refuses without those headers, so it stays off until Waverly decides (QUEUE cov-1).

Each event: eventId, seriesId, title, superTitle, subTitle, dateTime (epoch ms), lowestFace (+ lowestFees),
genres, artists [{id, name}] (often empty), venueName (room). Event page: /showdetails/<seriesId>/<eventId>.
Prices: lowestFace is the cheapest ticket before fees; fees go to extras. Performers come only from `artists`
(never from titles). Genre labels stay in extras (cabaret, Broadway, variety, pop culture: the music filter decides).
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

VERSION = 3   # v2: a superTitle ending in ":" leads the title; v3: acts named by the card's own cue words
API = "https://us-east1-venuetixprod.cloudfunctions.net/clientApi/client/calendar-and-carousel"
NY = ZoneInfo("America/New_York")


NAME = r"[A-Z][\w.'’-]*(?:\s+(?:[A-Z][\w.'’-]*|de|van|von|la|le)){1,3}"
CUES = [  # (field, pattern): explicit wording on the card that names the act
    ("superTitle", re.compile(rf"^Starring\s+({NAME})\s*$")),
    ("superTitle", re.compile(rf"^(?:Broadway|Ragtime|Hadestown)['’]s\s+({NAME})(?:\s+is(?:\s+the)?\.*)?\s*$")),
    ("subTitle", re.compile(rf"^(?i:Featuring|Starring|Hosted by|with)\s+({NAME})(?:\s+and Friends)?\s*$")),
    ("title", re.compile(rf"^({NAME})\s+with\s+({NAME})\s*$")),
]
NOT_PERSON = re.compile(r"\b(?:Night|Show|Cabaret|Club|Call|Lining|Stages|Queens|University|College|School|Studios?|Productions?|"
                        r"Project|Society|Choral|Sessions?|Superstar|Roulette|Swap|Remix|Concert|Variety|Party|Kids|Throwback|"
                        r"Comedy|Americana|Lightless|Feat|Doc|Gang|Women|Boys|Girls|Roles|Revolution|Words|Memories|Sunshine|"
                        r"Hope|Holidays?|Christmas|Santa|Elf|Spring|Winter|Class|Showcase|Sings?|Folk|Broadway|Jazz|Live|Tour)\b", re.I)


def cue_acts(e: dict) -> list[str]:
    """Act names the card states outright: 'Starring Faith Pasch', "Broadway's Keith White", 'with Taylor Pattie',
    'Seth Sikes with Tedd Firth'; or a title that is just a person's name ('Lauren Rose'). Prose is not read."""
    for f, rx in CUES:
        m = rx.match((e.get(f) or "").strip())
        if m:
            names = [g.strip() for g in m.groups() if g]
            if not any(re.match(r"(?:Most|Biggest|Best|Greatest|Favorite|Ultimate|New|Next)\b", n) or NOT_PERSON.search(n) for n in names):
                return names
    return []


def items_of(j: dict, site: str) -> list[dict]:
    out = []
    for e in j.get("events") or []:
        if not e.get("dateTime") or not e.get("title"):
            continue
        d = datetime.fromtimestamp(e["dateTime"] / 1000, NY)
        acts = [{"name": a["name"].strip(), "role": "headliner" if i == 0 else "support", "act_list": True}
                for i, a in enumerate(e.get("artists") or []) if isinstance(a, dict) and (a.get("name") or "").strip()]
        if not acts:
            acts = [{"name": n, "role": "headliner" if i == 0 else "support", "act_list": False, "basis": "card wording"}
                    for i, n in enumerate(cue_acts(e))]
        face, fees = e.get("lowestFace"), e.get("lowestFees")
        sup = (e.get("superTitle") or "").strip()
        # a superTitle ending in ':' is the name the page prints before the title ('Francesca Litterio: Identity Crisis')
        title = f"{sup} {e['title'].strip()}" if sup.endswith(":") else e["title"].strip()
        out.append({"title": title, "start": d.strftime("%Y-%m-%dT%H:%M:%S"),
                    "description": " · ".join(x.strip() for x in (None if sup.endswith(":") else sup, e.get("subTitle")) if x and x.strip()) or None,
                    "performers": acts or None,
                    "price_min": face if isinstance(face, (int, float)) and face > 0 else None,
                    "currency": "USD" if isinstance(face, (int, float)) and face > 0 else None,
                    "price_text": f"from ${face:g} + ${fees:g} fees" if isinstance(face, (int, float)) and face > 0 and isinstance(fees, (int, float)) else None,
                    "room": (e.get("venueName") or "").strip() or None,
                    "event_url": f"{site.rstrip('/')}/showdetails/{e.get('seriesId')}/{e.get('eventId')}",
                    "ticket_url": f"{site.rstrip('/')}/showdetails/{e.get('seriesId')}/{e.get('eventId')}",
                    "ticket_platform": "venuetix", "source_event_id": e.get("eventId"),
                    "extras": {"series_id": e.get("seriesId"), "super_title": e.get("superTitle") or None,
                               "sub_title": e.get("subTitle") or None, "fees_from": fees,
                               "genres": [g.get("name") for g in e.get("genres") or [] if isinstance(g, dict)] or None,
                               "tags": e.get("tags") or None, "weekday_shown": e.get("weekDay"),
                               "time_shown": f"{e.get('hour')}:{int(e.get('minutes') or 0):02d} {e.get('timeFormat')}"}})
    return out


def _render(site: str, ua: str) -> tuple[int, str]:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_context(user_agent=ua, locale="en-US", timezone_id="America/New_York").new_page()
        with pg.expect_response(lambda r: "calendar-and-carousel" in r.url, timeout=90_000) as ri:
            pg.goto(site, wait_until="domcontentloaded", timeout=90_000)
        r = ri.value
        status, body = r.status, r.text()
        br.close()
    return status, body


def collect(ctx, cfg: dict) -> list[dict]:
    site = cfg["site"].rstrip("/")
    route = cfg.get("route", "render")
    fetched = datetime.now().astimezone().isoformat(timespec="seconds")
    if route == "api_origin":
        p = ctx.get(API, headers={"Origin": site, "Referer": site + "/"}, max_age_h=0)
        status, body, src = p.status, p.body, p.url
        fetched = getattr(p, "fetched_at", fetched)
    else:
        from musicmap import config
        try:
            status, body = _render(site, config.USER_AGENT)
        except Exception as e:  # noqa: BLE001
            ctx.stats["errors"].append(f"venuetix render: {type(e).__name__}: {e}"[:300])
            return []
        src = site
        ctx.stats["requests"] = ctx.stats.get("requests", 0) + 1
    ctx.stats["venuetix_route"] = route
    ctx.stats["venuetix_status"] = status
    if status != 200:
        ctx.stats["errors"].append(f"venuetix: {status} ({route})")
        return []
    try:
        j = json.loads(body)
    except ValueError:
        ctx.stats["errors"].append("venuetix: answer is not JSON")
        return []
    items = items_of(j, site)
    for it in items:
        it.update(source_url=src, fetched_at=fetched)
    return items
