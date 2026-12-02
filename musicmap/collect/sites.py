"""D. Venue websites: homepage + up to ~8 linked pages per site (contact / about / events / calendar …).

One observation per site (source `venue_sites`, source_type `venue_site`). Sharded by host hash so
parallel jobs never touch the same host; inside a job a small thread pool works on different hosts at
once, each host with its own 3 s throttle and robots.txt check.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlsplit

import pandas as pd
from bs4 import BeautifulSoup

from ..events.parsers import detect_platforms, jsonld_events
from ..fetch import Fetcher
from . import schema
from .common import places_in, socials_in, ticketing_of, merge_ticketing
from .registry import source
from .util import Ctx, is_blocked

SKIP_HOSTS = re.compile(r"(instagram|facebook|fb\.com|tiktok|twitter|x\.com|youtube|youtu\.be|linktr\.ee|bandcamp|soundcloud|"
                        r"spotify|google\.|goo\.gl|yelp|tripadvisor|opentable|resy\.com|exploretock|toasttab|grubhub|doordash|"
                        r"ubereats|seamless|squareup\.com|square\.site|wixsite\.com/?$|eventbrite|ticketmaster|livenation|seatgeek|"
                        r"dice\.fm|ticketweb|axs\.com|songkick|bandsintown|ra\.co|donyc|ohmyrockness|wikipedia|wikidata|"
                        r"nyc\.gov|ny\.gov|\.gov$|nypl\.org/locations|apple\.com|amazon\.|linkedin|pinterest|mapquest|"
                        r"foursquare|allmenus|menupages|zomato|chownow|slice(life)?\.com|beyondmenu|menufy|order\.online|"
                        r"starbucks|dunkindonuts|mcdonalds|subway\.com|chipotle|sweetgreen|marriott|hilton|hyatt|ihg\.com)", re.I)
LINK_RX = re.compile(r"(contact|about|events?|calendar|shows?|music|live|schedule|tickets?|booking|book-?us|rent|rental|"
                     r"private|venue|visit|info|location|hours|whats-?on|lineup|concerts?|programs?|performances?|faq|space)", re.I)
EMAIL_RX = re.compile(r"(?<![\w.%+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,10})(?![\w-])")
EMAIL_JUNK = re.compile(r"(\.(png|jpg|jpeg|gif|webp|svg|css|js)$|example\.|sentry|wixpress|godaddy|domain\.com|"
                        r"yourname|email\.com|noreply|no-reply|@2x|wordpress|schema\.org|cloudflare)", re.I)
BOOKING_LOCAL = re.compile(r"^(book|booking|bookings|talent|music|band|bands|events?|private|rentals?|shows?|live|"
                           r"programming|concerts?|perform|entertainment|calendar|submissions?)", re.I)
PHONE_RX = re.compile(r"(?:tel:|\b)(\+?1[\s.\-]?)?\(?([2-9]\d{2})\)?[\s.\-]([2-9]\d{2})[\s.\-](\d{4})\b")
ADDR_RX = re.compile(r"(?<![\d.$,])\b(\d{1,5}(?:-\d{1,4})?\s+(?:[NSEW]\.?\s+|North\s+|South\s+|East\s+|West\s+)?(?:[A-Za-z0-9 .'’]{1,30}?\s)?"
                     r"(?:St(?:reet)?|Ave(?:nue)?|Av|Blvd|Boulevard|Pl(?:ace)?|Rd|Road|Broadway|Bowery|Sq(?:uare)?|Way|Ln|Lane|"
                     r"Dr(?:ive)?|Pkwy|Parkway|Terrace|Ct|Court|Plaza|Highway|Hwy|Tpke)\b\.?"
                     r"(?:,?\s*(?:#|Suite|Ste\.?|Fl(?:oor)?\.?|Unit)\s*[\w\-]+)?"
                     r"(?:,?\s*(?:New York|NYC|Brooklyn|Queens|Bronx|Staten Island|Manhattan|Long Island City|Astoria|Ridgewood|"
                     r"Flushing|Jamaica|Bushwick|Williamsburg|Greenpoint)\s*,?\s*(?:NY|New York)?\s*,?\s*(1[01]\d{3})?|"
                     r",?\s*(?:NY|New York),?\s*(1[01]\d{3})))")
CAPACITY_RX = re.compile(r"(?:capacity(?: of)?(?: up to)?|holds|accommodat(?:es|ing)(?: up to)?|up to)\s*:?\s*(\d{2,5})\s*"
                         r"(?:people|guests|persons|standing|seated|capacity)?", re.I)
RENTAL_RX = re.compile(r"(private (events?|parties|party)|event rental|venue rental|rent (the|our) (space|venue|room)|buyouts?|"
                       r"book (the|our) space)", re.I)
ICS_RX = re.compile(r"(webcal://[^\s\"'<>]+|https?://[^\s\"'<>]+?(?:\.ics|ical=1|/ical/?|outlook-ical=1)[^\s\"'<>]*)", re.I)


def site_root(u: str | None) -> str | None:
    u = schema.norm_url(u)
    if not u:
        return None
    sp = urlsplit(u)
    host = sp.netloc.lower()
    if SKIP_HOSTS.search(host) or ticketing_of(u):
        return None
    return f"{sp.scheme}://{host}/"


def candidate_sites() -> pd.DataFrame:
    """Distinct venue websites from all observations, with a priority score (small/DIY/music evidence first)."""
    O = schema.read_all()
    O = O[O["source"] != "venue_sites"]
    O = O[O["website"].notna()]
    O["root"] = O["website"].map(site_root)
    O = O[O["root"].notna()]
    O["host"] = O["root"].map(lambda u: urlsplit(u).netloc.lower().removeprefix("www."))
    pri_type = {"listing": 0, "directory": 0, "reference": 1, "venue_site": 1, "open_data": 2, "gov": 3}
    O["p"] = O["source_type"].map(pri_type).fillna(3)
    O.loc[O["music_evidence"].notna(), "p"] -= 1
    O = O.sort_values("root", key=lambda s: s.str.startswith("https").map({True: 0, False: 1}))
    g = O.groupby("host").agg(root=("root", "first"), priority=("p", "min"), n_obs=("obs_id", "size"),
                              names=("name", lambda s: sorted({x for x in s if isinstance(x, str)})[:5]),
                              sources=("source", lambda s: sorted(set(s))),
                              website=("website", "first")).reset_index()
    return g.sort_values(["priority", "n_obs"], ascending=[True, False])


def _text(soup):
    for el in soup(["script", "style", "noscript", "svg"]):
        el.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def analyze_site(root: str, interval: float = 3.0, max_pages: int = 9) -> dict:
    f = Fetcher("venue_sites", min_interval=interval, persist=True)
    out = {"root": root, "pages": [], "emails": set(), "phones": set(), "addresses": [], "socials": [], "ticketing": [],
           "calendar_url": None, "ical_url": None, "rss_url": None, "jsonld_events": 0, "event_dates": [],
           "music_evidence": [], "excl": set(), "dj": "none", "capacity": None, "rental": None, "places": [],
           "platforms": set(), "status": None, "blocked": None, "title": None}
    if f.allowed(root):
        rp = f._robots.get(f"{urlsplit(root).scheme}://{urlsplit(root).netloc}")
        try:
            cd = float(rp.crawl_delay(schema.config.USER_AGENT) or 0) if rp is not None else 0
        except (TypeError, ValueError):
            cd = 0
        if cd > 20:  # honouring e.g. Crawl-delay: 3600 for 9 pages would stall a worker for hours -> skip the site
            out["status"], out["blocked"] = 0, f"crawl_delay_{int(cd)}s"
            return out
    p = f.get(root, max_age_h=24 * 14)
    out["status"] = p.status
    b = is_blocked(p)
    if b or not p.ok:
        out["blocked"] = b
        return out
    pages = [(root, p)]
    soup = BeautifulSoup(p.body, "lxml")
    out["title"] = soup.title.get_text(" ", strip=True)[:150] if soup.title else None
    host = urlsplit(p.url).netloc.lower().removeprefix("www.")
    links = []
    for a in soup.find_all("a", href=True):
        try:
            h = urljoin(root, a["href"]).split("#")[0]
            hs = urlsplit(h)
        except ValueError:
            continue
        if hs.netloc.lower().removeprefix("www.") != host or not hs.scheme.startswith("http"):
            continue
        if re.search(r"\.(pdf|jpg|jpeg|png|gif|zip|mp3|mp4)$", hs.path, re.I):
            continue
        label = a.get_text(" ", strip=True)
        if LINK_RX.search(hs.path) or LINK_RX.search(label or ""):
            if h.rstrip("/") != root.rstrip("/") and h not in links:
                links.append(h)
    # events/calendar pages first, then contact/about
    links.sort(key=lambda u: (0 if re.search(r"event|calendar|show|music|live|concert|lineup|whats", u, re.I) else
                              1 if re.search(r"contact|about|book|rent|private|visit|info", u, re.I) else 2))
    for u in links[:max_pages - 1]:
        q = f.get(u, max_age_h=24 * 14)
        if q.ok and not is_blocked(q):
            pages.append((u, q))
    for u, pg in pages:
        html = pg.body
        out["pages"].append(u)
        out["platforms"] |= set(detect_platforms(html))
        for m in re.finditer(r"""(?:href|src|data-src|action)=["']([^"']+)["']""", html):
            try:
                merge_ticketing(out["ticketing"], ticketing_of(urljoin(u, m.group(1))))
            except ValueError:
                pass
        for m in re.finditer(r"mailto:([^\"'?<>\s]+)", html):
            out["emails"].add(m.group(1).lower())
        s = BeautifulSoup(html, "lxml")
        for ln in s.find_all("link", attrs={"type": re.compile(r"(rss|atom|calendar)", re.I)}):
            hr = ln.get("href")
            if hr:
                if "calendar" in (ln.get("type") or ""):
                    out["ical_url"] = out["ical_url"] or urljoin(u, hr)
                elif not re.search(r"comments", hr):
                    out["rss_url"] = out["rss_url"] or urljoin(u, hr)
        m = ICS_RX.search(html)
        if m and not out["ical_url"]:
            out["ical_url"] = m.group(1).replace("webcal://", "https://")
        evs = jsonld_events(html, u)
        if evs:
            out["jsonld_events"] += len(evs)
            out["event_dates"] += [str(e.get("start"))[:10] for e in evs if e.get("start")]
            for e in evs[:2]:
                merge_ticketing(out["ticketing"], ticketing_of(e.get("ticket_url")))
        out["places"] += [x for x in places_in(html) if x.get("street") or x.get("phone")][:2]
        txt = _text(s)
        for e in EMAIL_RX.findall(txt):
            out["emails"].add(e.lower())
        out["emails"] = {e.strip("\\/.,;:'\" ").lower() for e in out["emails"]}
        for m in PHONE_RX.finditer(txt):
            out["phones"].add(f"{m.group(2)}{m.group(3)}{m.group(4)}")
        for m in ADDR_RX.finditer(txt):
            if len(out["addresses"]) < 4 and m.group(0) not in out["addresses"]:
                out["addresses"].append(m.group(0).strip(" ,"))
        out["socials"] += [x for x in socials_in(html) if x not in out["socials"]]
        if re.search(r"event|calendar|show|music|live|concert|lineup|whats", u, re.I) and u != root and not out["calendar_url"]:
            out["calendar_url"] = u
        if len(out["music_evidence"]) < 3:
            out["music_evidence"] += schema.music_evidence(txt, u, kind="venue_site_text", max_items=3 - len(out["music_evidence"]))
        out["excl"] |= set(schema.exclusion_signals(txt))
        dj = schema.dj_evidence(txt)
        if dj != "none" and (out["dj"] in ("none", "generic")):
            out["dj"] = dj
        m = CAPACITY_RX.search(txt)
        if m and not out["capacity"] and 10 <= int(m.group(1)) <= 30000:
            out["capacity"] = int(m.group(1))
        m = RENTAL_RX.search(txt)
        if m and not out["rental"]:
            a = max(0, m.start() - 60)
            out["rental"] = schema.clip(txt[a:a + 200])
    out["fetch"] = f.stats
    return out


def _row(ctx: Ctx, cand: dict, a: dict):
    emails = sorted(e for e in a["emails"] if not EMAIL_JUNK.search(e) and len(e) < 80)
    booking = [e for e in emails if BOOKING_LOCAL.search(e.split("@")[0])]
    pl = a["places"][0] if a["places"] else {}
    addr = pl.get("address_raw") or (a["addresses"][0] if a["addresses"] else None)
    phones = sorted(a["phones"])
    tick = a["ticketing"]
    for pf in a["platforms"]:
        if pf not in ("squarespace", "wix", "tw_wordpress", "wp_featured_cards") and not any(t["platform"] == pf for t in tick):
            tick.append({"platform": pf, "account_or_venue_id": None, "url": None})
    dates = sorted(d for d in a["event_dates"] if re.match(r"\d{4}-\d\d-\d\d", d))
    ctx.add(source_record_id=urlsplit(a["root"]).netloc.lower(), source_url=a["root"],
            name=pl.get("name") or (cand.get("names") or [None])[0], alt_names=[a["title"]] if a.get("title") else None,
            category_raw="venue website" + (f" ({', '.join(pl.get('types', []))})" if pl.get("types") else ""),
            status_raw=f"http {a['status']}" + (f" blocked:{a['blocked']}" if a.get("blocked") else ""),
            address_raw=addr, street=pl.get("street") or (addr.split(",")[0] if addr else None), city=pl.get("city"),
            zip=pl.get("zip") or schema.zip5(addr), lat=pl.get("lat"), lon=pl.get("lon"),
            phone=pl.get("phone") or (phones[0] if phones else None), email=pl.get("email") or (emails[0] if emails else None),
            booking_email=booking[0] if booking else None, website=a["root"],
            contact_url=next((u for u in a["pages"] if re.search(r"contact", u, re.I)), None), socials=a["socials"][:10],
            calendar_url=a["calendar_url"], ical_url=a["ical_url"], rss_url=a["rss_url"], ticketing=tick,
            jsonld_events=a["jsonld_events"] > 0, capacity=a["capacity"], music_evidence=a["music_evidence"][:3],
            dj_evidence=a["dj"], exclusion_signals=sorted(a["excl"]), last_event_seen=dates[-1] if dates else None,
            hours=pl.get("hours"),
            other_emails=emails[1:6] or None, other_phones=phones[1:4] or None, other_addresses=a["addresses"][1:3] or None,
            rental_excerpt=a["rental"], pages_fetched=len(a["pages"]), jsonld_event_count=a["jsonld_events"] or None,
            referenced_by=cand.get("names"), referenced_sources=cand.get("sources"))


@source("venue_sites", "venue_site", url="(websites found in A–C)",
        method="homepage + ≤8 same-site pages (events/contact/about…), 3 s/host, robots respected; sharded by host hash", group="D")
def venue_sites(ctx: Ctx, threads: int = 8):
    C = candidate_sites()
    ctx.stats["candidates_total"] = len(C)
    C = C[[int(hashlib.md5(h.encode()).hexdigest(), 16) % ctx.shard_n == ctx.shard_i for h in C["host"]]]
    todo = [r for r in C.to_dict("records") if not ctx.ckpt.done(r["host"])]
    ctx.stats["candidates_shard"] = len(C)
    lock = threading.Lock()
    done_n = 0
    t_flush = time.time()
    from concurrent.futures import TimeoutError as FTimeout
    ex = ThreadPoolExecutor(max_workers=threads)
    futs = {}
    it = iter(todo)

    def submit_next():
        try:
            c = next(it)
        except StopIteration:
            return False
        futs[ex.submit(analyze_site, c["root"])] = c
        return True

    for _ in range(threads * 2):
        if not submit_next():
            break
    while futs:
        try:
            fu = next(as_completed(list(futs), timeout=max(30, ctx.time_left())))
        except FTimeout:
            ctx.notes.append(f"deadline: abandoned {len(futs)} in-flight sites (slow hosts)")
            ctx.status = "partial"
            break
        c = futs.pop(fu)
        try:
            a = fu.result()
            with lock:
                _row(ctx, c, a)
                ctx.stats["records"] = ctx.stats.get("records", 0) + 1
                if a.get("blocked"):
                    ctx.stats["sites_blocked"] = ctx.stats.get("sites_blocked", 0) + 1
        except Exception as e:  # one bad site must not stop the shard
            ctx.stats["site_errors"] = ctx.stats.get("site_errors", 0) + 1
            if ctx.stats["site_errors"] <= 5:
                ctx.notes.append(f"{c['root']}: {type(e).__name__}: {str(e)[:120]}")
        ctx.ckpt.mark(c["host"])
        done_n += 1
        if time.time() - t_flush > 300:
            ctx.flush(); t_flush = time.time()
        if not ctx.out_of_time():
            submit_next()
    ex.shutdown(wait=False, cancel_futures=True)
    ctx.stats["sites_done_this_run"] = done_n
    if len(todo) > done_n:
        ctx.status = "partial"
