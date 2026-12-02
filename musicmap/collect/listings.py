"""C. Listing and event sites (DIY / small-venue priority)."""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from ..events.parsers import jsonld_events, next_data
from . import schema
from .common import VenueAgg, places_in, socials_in, ticketing_of, merge_ticketing
from .registry import source
from .util import Blocked, Ctx

NYC_CITY_RX = re.compile(r"\b(new york|nyc|manhattan|brooklyn|queens|bronx|staten island|astoria|long island city|"
                         r"ridgewood|flushing|jamaica|harlem|williamsburg|bushwick|greenpoint)\b", re.I)


def _robots(ctx: Ctx, url: str):
    f = ctx.fetcher()
    ok = f.allowed(url)
    ctx.robots = "allowed" if ok else "disallowed"
    if not ok:
        ctx.status = "blocked"
        ctx.notes.append(f"robots.txt disallows {url}")
    return ok


def _emit(ctx: Ctx, agg: VenueAgg, url_key=False):
    for key, d in agg.rows():
        ctx.stats["records"] = ctx.stats.get("records", 0) + d["extras"].get("events_listed", 0)
        rid = d.pop("source_record_id", None) or key
        ctx.add(source_record_id=rid, **{k: v for k, v in d.items() if k in schema.COLUMNS or k == "extras"})


# ---------------------------------------------------------------- Oh My Rockness --
@source("ohmyrockness", "listing", url="https://www.ohmyrockness.com/venues/all",
        method="venues/all list, then each venue page (schema.org MusicEvent JSON-LD)", group="C")
def ohmyrockness(ctx: Ctx):
    base = "https://www.ohmyrockness.com/venues/all"
    if not _robots(ctx, base):
        return
    p = ctx.get(base, max_age_h=24 * 3)
    if not p.ok:
        raise RuntimeError(f"venues/all -> {p.status}")
    soup = BeautifulSoup(p.body, "lxml")
    entries = [(a.get_text(" ", strip=True), urljoin(base, a["href"])) for a in soup.select("div.entry a[href^='/venues/']")]
    entries = [e for e in entries if not e[1].endswith("/all")]
    ctx.stats["venues_listed"] = len(entries)
    entries = entries[ctx.shard_i::ctx.shard_n]
    for i, (name, url) in enumerate(entries):
        if ctx.ckpt.done(url):
            continue
        if ctx.out_of_time():
            break
        pg = ctx.get(url, max_age_h=24 * 3)
        ctx.stats["records"] = ctx.stats.get("records", 0) + 1
        agg = VenueAgg()
        m = re.search(r"\(([^)]+)\)\s*$", name)
        city_hint = m.group(1) if m else None
        key = url
        agg.see(key, name=name, source_url=url, source_record_id=url.rsplit("/", 1)[-1],
                category_raw="music venue (Oh My Rockness NYC venue list)",
                music_evidence=[{"kind": "listing_site", "excerpt": "Listed in Oh My Rockness 'All New York City Venues'", "url": url}],
                extras={"city_hint": city_hint})
        if pg.ok:
            for ev in jsonld_events(pg.body, url):
                a = ev.get("venue_address") or {}
                agg.see(key, address_raw=a.get("full"), street=(a.get("full") or "").split("\n")[0].strip() or None,
                        zip=a.get("postal_code") or schema.zip5(a.get("full")), city=None,
                        alt_name=ev.get("venue_name"),
                        event={"title": ev.get("title"), "date": ev.get("start"), "url": ev.get("event_url"),
                               "ticket_url": ev.get("ticket_url")})
        else:
            agg.see(key, extras={"city_hint": city_hint, "page_status": pg.status})
        for k, d in agg.rows():
            if d.get("address_raw"):
                parts = [x.strip() for x in d["address_raw"].split("\n") if x.strip()]
                d["street"] = parts[0] if parts else None
                if len(parts) > 1:
                    d["city"] = parts[1].split(",")[0]
            rid = d.pop("source_record_id")
            ctx.add(source_record_id=rid, **d)
        ctx.ckpt.mark(url)
        if i % 50 == 0:
            ctx.flush()


# ---------------------------------------------------------------- Songkick --
def _songkick_venue(ctx: Ctx, url: str) -> dict:
    out = {}
    pg = ctx.get(url, max_age_h=24 * 7)
    if not pg.ok:
        return {"page_status": pg.status}
    pl = [p for p in places_in(pg.body) if p.get("name")]
    if pl:
        out.update({k: v for k, v in pl[0].items() if v})
    soup = BeautifulSoup(pg.body, "lxml")
    txt = soup.get_text(" | ", strip=True)
    m = re.search(r"Capacity:?\s*\|?\s*([\d,]{2,7})", txt)
    if m:
        out["capacity"] = m.group(1).replace(",", "")
    m = re.search(r"(\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4})", txt)
    if m and not out.get("phone"):
        out["phone"] = m.group(1)
    for a in soup.select("a[href]"):
        h = a["href"]
        if h.startswith("http") and "songkick" not in h and a.get_text(strip=True).lower() in ("website", "official website", "venue website"):
            out.setdefault("website", h)
    evs = jsonld_events(pg.body, url)
    out["events"] = evs
    return out


@source("songkick", "listing", url="https://www.songkick.com/metro-areas/7644-us-new-york-nyc",
        method="metro calendar pages (JSON-LD) + each venue page", group="C")
def songkick(ctx: Ctx):
    base = "https://www.songkick.com/metro-areas/7644-us-new-york-nyc"
    if not _robots(ctx, base):
        return
    agg = ctx.ckpt.get("agg") or {}
    page = int(ctx.ckpt.get("page", 1))
    links = ctx.ckpt.get("links") or {}
    if not ctx.ckpt.get("calendar_done"):
        while page <= 400 and not ctx.out_of_time():
            p = ctx.get(f"{base}?page={page}", max_age_h=20)
            if not p.ok:
                ctx.notes.append(f"calendar page {page} -> {p.status}")
                break
            evs = jsonld_events(p.body, p.url)
            if not evs:
                break
            soup = BeautifulSoup(p.body, "lxml")
            for a in soup.select("a[href*='/venues/']"):
                t = a.get_text(" ", strip=True)
                if t:
                    links.setdefault(t.lower(), urljoin(base, a["href"].split("?")[0]))
            for e in evs:
                a = e.get("venue_address") or {}
                vn = e.get("venue_name")
                if not vn:
                    continue
                d = agg.setdefault(vn.lower(), {"name": vn, "events": 0, "dates": [], "titles": [], "tickets": []})
                d["events"] += 1
                d["dates"].append((e.get("start") or "")[:10])
                if len(d["titles"]) < 3 and e.get("title"):
                    d["titles"].append([e["title"], e.get("event_url")])
                for k, v in (("street", a.get("street")), ("city", a.get("city")), ("zip", a.get("postal_code")),
                             ("lat", a.get("lat")), ("lon", a.get("lon")), ("website", e.get("venue_url"))):
                    if v and not d.get(k):
                        d[k] = v
            ctx.stats["records"] = ctx.stats.get("records", 0) + len(evs)
            page += 1
            ctx.ckpt.set("page", page); ctx.ckpt.set("agg", agg); ctx.ckpt.set("links", links)
            if page % 10 == 0:
                ctx.ckpt.save()
        else:
            pass
        if not ctx.out_of_time():
            ctx.ckpt.set("calendar_done", True)
        ctx.stats["calendar_pages"] = page - 1
        ctx.ckpt.save()
    # one observation per venue; venue pages for details
    for vkey, d in sorted(agg.items()):
        if ctx.ckpt.done(vkey):
            continue
        if ctx.out_of_time():
            return
        vurl = links.get(vkey)
        det = _songkick_venue(ctx, vurl) if vurl else {}
        dates = sorted(x for x in d["dates"] if x)
        tick = []
        for e in det.get("events") or []:
            merge_ticketing(tick, ticketing_of(e.get("ticket_url")))
        sk_id = re.search(r"/venues/(\d+)", vurl or "")
        if sk_id:
            merge_ticketing(tick, {"platform": "songkick", "account_or_venue_id": sk_id.group(1), "url": vurl})
        web = det.get("website") or d.get("website")
        same = [s for s in det.get("same_as", []) if s]
        ctx.add(source_record_id=sk_id.group(1) if sk_id else vkey, source_url=vurl or base,
                name=d["name"], alt_names=[det["name"]] if det.get("name") and det.get("name") != d["name"] else None,
                street=det.get("street") or d.get("street"), city=det.get("city") or d.get("city"),
                zip=det.get("zip") or d.get("zip"),
                address_raw=det.get("address_raw") or ", ".join(x for x in (d.get("street"), d.get("city"), "NY", d.get("zip")) if x),
                lat=det.get("lat") or d.get("lat"), lon=det.get("lon") or d.get("lon"),
                phone=det.get("phone"), website=web, socials=[s for s in same if schema.SOCIAL_RX.search(s)],
                capacity=det.get("capacity"), calendar_url=(vurl.rstrip("/") + "/calendar") if vurl else None,
                ticketing=tick, jsonld_events=bool(det.get("events")),
                music_evidence=[{"kind": "listed_event", "excerpt": schema.clip(t), "url": u} for t, u in d["titles"]],
                exclusion_signals=sorted({s for t, _ in d["titles"] for s in schema.exclusion_signals(t)}),
                last_event_seen=dates[-1] if dates else None, category_raw="concert venue (Songkick NYC metro)",
                events_listed=d["events"], first_event_seen=dates[0] if dates else None,
                venue_page_status=det.get("page_status"))
        ctx.ckpt.mark(vkey)
        if len(ctx.rows) >= 50:
            ctx.flush()


# ---------------------------------------------------------------- Dice --
NYC_DICE_CITIES = {"new york", "new york city", "brooklyn", "queens", "bronx", "the bronx", "staten island", "manhattan",
                   "nyc", "long island city", "ridgewood", "astoria"}


def _dice_venue_obs(ctx: Ctx, url: str, nd: dict) -> bool:
    pp = (nd.get("props") or {}).get("pageProps") or {}
    prof = pp.get("profile") or {}
    v = prof.get("venue") or {}
    if not v:
        return False
    city = (v.get("city") or {})
    loc = v.get("location") or {}
    addr = v.get("address") or ""
    nyc = ((city.get("name") or "").lower() in NYC_DICE_CITIES or
           schema.is_nyc(None, schema.zip5(addr), loc.get("lat"), loc.get("lng")) or
           bool(re.search(r"\b(brooklyn|queens|bronx|staten island|new york),?\s*(ny)?\s*1[01]\d{3}", addr, re.I)))
    if not nyc:
        return False
    links = v.get("links") or {}
    contacts = v.get("contacts") or {}
    evs, dates = [], []
    for sec in prof.get("sections") or []:
        for e in (sec.get("events") or sec.get("items") or []):
            if isinstance(e, dict):
                ee = e.get("event") if isinstance(e.get("event"), dict) else e
                nm = ee.get("name")
                dd = ee.get("dates")
                dt = dd.get("event_start_date") if isinstance(dd, dict) else ee.get("date")
                if nm:
                    evs.append(nm)
                if dt:
                    dates.append(str(dt)[:10])
    slug = v.get("slug") or url.rstrip("/").rsplit("/", 1)[-1]
    ctx.add(source_record_id=slug, source_url=url, name=v.get("name"), address_raw=addr,
            street=addr.split(",")[0] if addr else None, city=city.get("name"), zip=schema.zip5(addr),
            lat=loc.get("lat"), lon=loc.get("lng"), phone=contacts.get("phone"), email=contacts.get("email"),
            website=links.get("website"), socials=[links[k] for k in ("facebook", "instagram", "twitter", "tiktok", "youtube", "soundcloud") if links.get(k)],
            capacity=v.get("capacity"), ticketing=[{"platform": "dice", "account_or_venue_id": slug, "url": url, "dice_id": v.get("id")}],
            calendar_url=url, jsonld_events=bool(evs), category_raw="dice venue",
            music_evidence=[{"kind": "listed_event", "excerpt": schema.clip(t), "url": url} for t in evs[:3]] or
                           [{"kind": "listing_site", "excerpt": "Dice venue profile", "url": url}],
            exclusion_signals=sorted({s for t in evs for s in schema.exclusion_signals(t)}),
            dj_evidence=schema.dj_evidence(" ".join(evs + [v.get("description") or ""])),
            last_event_seen=max(dates) if dates else None, events_listed=len(evs),
            dice_followers=v.get("followers_count"), dice_attributes=v.get("attributes") or None)
    return True


@source("dice", "listing", url="https://dice.fm/browse/new-york",
        method="browse page __NEXT_DATA__ + every venue page in the venue sitemap, NYC kept by city/address/coords", group="C")
def dice(ctx: Ctx):
    if not _robots(ctx, "https://dice.fm/browse/new-york"):
        return
    from ..sources.leads import nextjs_events
    if ctx.shard_i == 0 and not ctx.ckpt.get("browse_done"):
        agg = VenueAgg()
        for u in ("https://dice.fm/browse/new-york", "https://dice.fm/browse/new_york-5bbf4db0f06331478e9b2c59"):
            p = ctx.get(u, max_age_h=20, raise_blocked=False)
            nd = next_data(p.body) if p.ok else None
            if not nd:
                ctx.notes.append(f"browse {u} -> {p.status}")
                continue
            for e in nextjs_events(nd, u):
                a = e.get("venue_address") or {}
                key = e.get("venue_url") or (e.get("venue_name") or "").lower()
                agg.see(key, name=e.get("venue_name"), source_url=e.get("venue_url") or u, address_raw=a.get("full"),
                        street=(a.get("full") or "").split(",")[0] or None, zip=a.get("postal_code"),
                        lat=a.get("lat"), lon=a.get("lon"), category_raw="dice browse event venue",
                        event={"title": e.get("title"), "date": e.get("start"), "url": e.get("event_url"),
                               "ticket_url": e.get("event_url")})
            break
        for key, d in agg.rows():
            ctx.add(source_record_id=key, **d)
        ctx.ckpt.set("browse_done", True)
        ctx.flush()
    idx = ctx.get("https://dice.fm/sitemaps/venues/sitemap.xml", max_age_h=24 * 3)
    subs = re.findall(r"<loc>([^<]+)</loc>", idx.body) if idx.ok else []
    urls = []
    for sm in subs:
        p = ctx.get(sm, max_age_h=24 * 3)
        urls += re.findall(r"<loc>(https://dice\.fm/venue/[^<]+)</loc>", p.body if p.ok else "")
    urls = sorted(set(urls))
    ctx.stats["sitemap_venues"] = len(urls)
    kept = int(ctx.ckpt.get("kept", 0))
    for u in urls[ctx.shard_i::ctx.shard_n]:
        if ctx.ckpt.done(u):
            continue
        if ctx.out_of_time():
            break
        p = ctx.get(u, max_age_h=24 * 7, raise_blocked=False)
        ctx.stats["records"] = ctx.stats.get("records", 0) + 1
        if p.status == 429:
            ctx.notes.append("429 from dice venue pages; stopping"); ctx.status = "partial"; break
        nd = next_data(p.body) if p.ok else None
        if nd and _dice_venue_obs(ctx, u, nd):
            kept += 1
        ctx.ckpt.mark(u)
        ctx.ckpt.set("kept", kept)
        if len(ctx.rows) >= 25 or ctx.stats["records"] % 200 == 0:
            ctx.flush()
    ctx.stats["nyc_venues_kept"] = kept


# ---------------------------------------------------------------- DoNYC --
DONYC = "https://donyc.com"


def _donyc_cards(soup, page_url):
    out = []
    for c in soup.select(".standard-card[data-card-kind=event]"):
        a = c.select_one("a.card-link")
        dp = c.select_one(".details p.date")
        if not a:
            continue
        ps = [x.get_text(" ", strip=True) for x in c.select(".details p")
              if "date" not in (x.get("class") or []) and "enrichment" not in (x.get("class") or [])]
        enr = c.select_one(".details p.enrichment")
        enr = enr.get_text(" ", strip=True) if enr else ""
        parts = [x.strip() for x in re.split(r"\s*(?:•|â¢|â\x80¢)\s*", enr) if x.strip()]
        m = re.search(r"/events/(\d{4})/(\d{1,2})/(\d{1,2})/", a["href"])
        out.append({"title": c.select_one("h3").get_text(" ", strip=True) if c.select_one("h3") else None,
                    "date": f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else None,
                    "when": dp.get_text(" ", strip=True) if dp else None,
                    "venue": ps[-1] if ps else None, "hood": parts[1] if len(parts) > 1 else None,
                    "genres": parts[2:], "kind": parts[0] if parts else None, "url": urljoin(page_url, a["href"])})
    return out


def _donyc_venue_page(ctx: Ctx, url: str) -> dict:
    p = ctx.get(url, max_age_h=24 * 7)
    if not p.ok:
        return {"page_status": p.status}
    soup = BeautifulSoup(p.body, "lxml")
    out = {"page_status": p.status}
    h1 = soup.find("h1")
    out["name"] = h1.get_text(" ", strip=True) if h1 else None
    maps = soup.find("a", href=re.compile(r"maps\.google\.com/\?q="))
    if maps:
        from urllib.parse import unquote
        out["address_raw"] = unquote(maps["href"].split("q=", 1)[1]).replace("+", " ")
    txt = soup.get_text(" | ", strip=True)
    m = re.search(r"(\(?\d{3}\)?[.\-\s]\d{3}[.\-\s]\d{4})", txt)
    out["phone"] = m.group(1) if m else None
    m = re.search(r"Capacity\s*-\s*([\d,]+)", txt)
    out["capacity"] = m.group(1).replace(",", "") if m else None
    m = re.search(r"\|\s*(\d+)\s+upcoming\s*\|", txt)
    out["upcoming"] = int(m.group(1)) if m else None
    ext = [a["href"] for a in soup.find_all("a", href=True) if a["href"].startswith("http")
           and not re.search(r"(donyc\.com|dostuff|domorestuff|maps\.google|nivassoc|do\d{3}\.com|dolosangeles|dosavannah|//(www\.)?do[a-z0-9]{2,12}\.com|apple\.com|google\.com/store|play\.google)", a["href"])]
    out["socials"] = [u for u in ext if schema.SOCIAL_RX.search(u) and not re.search(r"donewyorkcity|doNYC", u, re.I)]
    webs = [u for u in ext if not schema.SOCIAL_RX.search(u) and not ticketing_of(u)]
    out["website"] = webs[0] if webs else None
    out["ticketing"] = [t for t in (ticketing_of(u) for u in ext) if t]
    out["niva"] = "Live Independent" in txt
    out["cards"] = _donyc_cards(soup, url)
    m = re.search(r"\|\s*About\s*\|\s*About\s*\|\s*([^|]{20,})", txt)
    out["about"] = m.group(1) if m else None
    return out


@source("donyc", "listing", url="https://donyc.com/venues",
        method="venue directory (/venues?page=N) + daily music listings + each /venues/<slug> page", group="C")
def donyc(ctx: Ctx):
    if not _robots(ctx, f"{DONYC}/venues"):
        return
    venues = ctx.ckpt.get("venues") or {}
    if not ctx.ckpt.get("dir_done"):
        page = int(ctx.ckpt.get("dir_page", 1))
        while page < 400 and not ctx.out_of_time():
            u = f"{DONYC}/venues" + (f"?page={page}" if page > 1 else "")
            p = ctx.get(u, max_age_h=24)
            if not p.ok:
                ctx.notes.append(f"directory page {page} -> {p.status}"); break
            soup = BeautifulSoup(p.body, "lxml")
            n_new = 0
            for a in soup.select("a.card-link[href*='/venues/'], a[href^='/venues/'], a[href^='../venues/']"):
                href = urljoin(u, a["href"]).split("?")[0]
                if not re.search(r"/venues/[^/]+$", href):
                    continue
                label = a.get_text(" | ", strip=True)
                if href not in venues:
                    venues[href] = {"label": label, "from": "directory"}; n_new += 1
            page += 1
            ctx.ckpt.set("dir_page", page)
            if not soup.find("a", string=re.compile(r"^\s*Next\s*$")) or n_new == 0:
                break
        ctx.ckpt.set("dir_done", True); ctx.ckpt.set("venues", venues); ctx.ckpt.save()
        ctx.stats["directory_pages"] = page - 1
    # daily music listings: event evidence + venues not in the directory
    ev_by_venue = ctx.ckpt.get("ev_by_venue") or {}
    if not ctx.ckpt.get("days_done"):
        d0 = date.today()
        i = int(ctx.ckpt.get("day_i", 0))
        empty_streak = 0
        while i < 180 and not ctx.out_of_time():
            d = d0 + timedelta(days=i)
            n_day = 0
            for pg in range(1, 30):
                u = f"{DONYC}/events/music/{d.year}/{d.month}/{d.day}" + (f"?page={pg}" if pg > 1 else "")
                p = ctx.get(u, max_age_h=20)
                if not p.ok:
                    break
                cards = _donyc_cards(BeautifulSoup(p.body, "lxml"), u)
                if not cards:
                    break
                n_day += len(cards)
                for c in cards:
                    if not c["venue"]:
                        continue
                    e = ev_by_venue.setdefault(c["venue"], {"n": 0, "dates": [], "titles": [], "hood": c["hood"], "genres": []})
                    e["n"] += 1
                    if c["date"]:
                        ds = sorted(set(e["dates"] + [c["date"]]))
                        e["dates"] = [ds[0], ds[-1]] if len(ds) > 1 else ds
                    if len(e["titles"]) < 3:
                        e["titles"].append([c["title"], c["url"]])
                    e["genres"] = sorted(set(e["genres"]) | set(c["genres"]))[:8]
            ctx.stats["records"] = ctx.stats.get("records", 0) + n_day
            empty_streak = empty_streak + 1 if n_day == 0 else 0
            i += 1
            ctx.ckpt.set("day_i", i); ctx.ckpt.set("ev_by_venue", ev_by_venue)
            if i % 7 == 0:
                ctx.ckpt.save()
            if empty_streak >= 5:
                break
        ctx.stats["days_scanned"] = i
        if not ctx.out_of_time():
            ctx.ckpt.set("days_done", True)
        ctx.ckpt.save()
    # venues seen only in listings -> guess slug (DoNYC slugs = slugified names)
    known_names = {}
    for href, v in venues.items():
        known_names[(v.get("label") or "").split(" | ")[0].strip().lower()] = href
    for vn in ev_by_venue:
        if vn.lower() not in known_names:
            slug = re.sub(r"[^a-z0-9]+", "-", vn.lower().replace("'", "-").replace("’", "-").replace("&", "and")).strip("-")
            href = f"{DONYC}/venues/{slug}"
            venues.setdefault(href, {"label": vn, "from": "listing_slug_guess"})
            known_names[vn.lower()] = href
    ctx.ckpt.set("venues", venues)
    name_of = {href: (v.get("label") or "").split(" | ")[0].strip() for href, v in venues.items()}
    ev_lookup = {vn.lower(): e for vn, e in ev_by_venue.items()}
    for href in sorted(venues):
        if ctx.ckpt.done(href):
            continue
        if ctx.out_of_time():
            return
        det = _donyc_venue_page(ctx, href)
        nm = det.get("name") or name_of[href]
        if det.get("page_status") != 200 and venues[href]["from"] == "listing_slug_guess":
            nm = name_of[href]
        e = ev_lookup.get(nm.lower()) or ev_lookup.get(name_of[href].lower()) or {}
        cards = det.get("cards") or []
        titles = [[c["title"], c["url"]] for c in cards[:3]] or e.get("titles", [])
        dates = sorted([c["date"] for c in cards if c.get("date")] + e.get("dates", []))
        label_parts = (venues[href].get("label") or "").split(" | ")
        about = det.get("about") or ""
        ctx.add(source_record_id=href.rsplit("/", 1)[-1], source_url=href if det.get("page_status") == 200 else None,
                name=nm, address_raw=det.get("address_raw") or (label_parts[1] if len(label_parts) > 1 else None),
                street=(det.get("address_raw") or "").split(",")[0] or (label_parts[1] if len(label_parts) > 1 else None),
                city="New York" if not det.get("address_raw") else None, zip=schema.zip5(det.get("address_raw")),
                phone=det.get("phone"), website=det.get("website"), socials=det.get("socials"),
                capacity=det.get("capacity"), calendar_url=href if det.get("page_status") == 200 else None,
                ticketing=det.get("ticketing"), category_raw="donyc venue" + (f" ({venues[href]['from']})"),
                music_evidence=[{"kind": "listed_event", "excerpt": schema.clip(t), "url": u} for t, u in titles if t] +
                               ([{"kind": "listing_genres", "excerpt": ", ".join(e.get("genres", [])), "url": None}] if e.get("genres") else []) +
                               schema.music_evidence(about, href, kind="venue_about", max_items=1),
                exclusion_signals=sorted(set(schema.exclusion_signals(" ".join(t for t, _ in titles if t) + " " + about))),
                dj_evidence=schema.dj_evidence(" ".join(t for t, _ in titles if t) + " " + about),
                last_event_seen=dates[-1] if dates else None,
                neighborhood=(label_parts[2] if len(label_parts) > 2 else None) or e.get("hood"),
                music_events_in_listings=e.get("n"), upcoming_on_venue_page=det.get("upcoming"),
                niva_live_independent=det.get("niva") or None, page_status=det.get("page_status"),
                about_excerpt=schema.clip(about))
        ctx.ckpt.mark(href)
        if len(ctx.rows) >= 50:
            ctx.flush()


# ---------------------------------------------------------------- re-probes of blocked / JS-only sources --
REPROBES = {
    "eventbrite": ("https://www.eventbrite.com/d/ny--new-york/music--events/", "listing"),
    "resident_advisor": ("https://ra.co/events/us/newyork", "listing"),
    "bandsintown": ("https://www.bandsintown.com/c/new-york-ny", "listing"),
    "ohmyrockness_shows_api": ("https://www.ohmyrockness.com/api/shows.json", "listing"),
    "niva_directory": ("https://portal.nivassoc.org/directory/FindStartsWith?term=B", "directory"),
    "seetickets": ("https://www.seetickets.us/", "listing"),
    "axs": ("https://www.axs.com/venues", "listing"),
    "shotgun": ("https://shotgun.live/en/cities/new-york", "listing"),
    "tixr": ("https://www.tixr.com/", "listing"),
    "eventworld": ("https://www.eventworld.com/new-york/concerts/folk", "listing"),
    "mood_musicofourdesire": ("https://events.musicofourdesire.com/events/New-York-City/genre/experimental", "listing"),
    "nycgovparks_events": ("https://www.nycgovparks.org/events/music", "gov"),
    "brooklynvegan_tags": ("https://www.brooklynvegan.com/tag/nyc-shows/", "listing"),
    "bklynlibrary_calendar": ("https://www.bklynlibrary.org/calendar", "gov"),
    "nyc_cecm_pages": ("https://www.nyc.gov/site/cecm/permitting/permitted-events.page", "gov"),
    "night_after_night": ("https://nightafternight.substack.com/p/the-night-after-night-watch", "listing"),
    "bushwickdaily_events": ("https://bushwickdaily.com/wp-json/tribe/events/v1/venues?per_page=50", "listing"),
    "hothousejazz": ("https://www.hothousejazz.com/venue", "listing"),
    "wikidata_sparql": ("https://query.wikidata.org/sparql?query=SELECT%20%3Fx%20WHERE%20%7B%7D", "reference"),
    "overpass_api": ("https://overpass-api.de/api/interpreter", "open_data"),
    "musicbrainz_api": ("https://musicbrainz.org/ws/2/place?query=area:Brooklyn&fmt=json", "reference"),
    "wbgo_calendar": ("https://www.wbgo.org/jazz-calendar", "listing"),
    "nypl_events": ("https://www.nypl.org/events/calendar?keyword=concert", "gov"),
    "ticketweb_venues": ("https://www.ticketweb.com/venue/", "listing"),
    "universe_explore": ("https://www.universe.com/explore/new-york-ny", "listing"),
}
JS_ONLY = {"hothousejazz", "wbgo_calendar", "nypl_events", "universe_explore"}


def _make_probe(name, url, stype):
    def fn(ctx: Ctx):
        ctx.url = url
        f = ctx.fetcher(persist=False)
        if not f.allowed(url):
            ctx.robots = "disallowed"; ctx.status = "blocked"; ctx.notes.append("robots.txt disallows"); return
        ctx.robots = "allowed"
        p = f.get(url)
        from .util import is_blocked
        b = is_blocked(p)
        if b:
            ctx.status = "blocked"; ctx.notes.append(f"re-probe {datetime_now()}: {b}"); return
        if name in JS_ONLY:
            ctx.status = "empty"; ctx.notes.append(f"re-probe: HTTP {p.status} but listings are JavaScript-rendered / no parseable records"); return
        if p.status == 404:
            ctx.status = "empty"; ctx.notes.append("re-probe: 404 (route not available)"); return
        ctx.status = "skipped"; ctx.notes.append(f"re-probe: HTTP {p.status}; reachable but no collector (no venue records on page)")
    fn.__name__ = f"probe_{name}"
    source(name, stype, url=url, method="re-probe only (status recorded; no collection)", group="C" if stype in ("listing", "directory") else ("A" if stype == "gov" else "B"))(fn)


def datetime_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


for _n, (_u, _t) in REPROBES.items():
    _make_probe(_n, _u, _t)


# ---------------------------------------------------------------- NYC Jazz Record club directory (PDF) --
@source("nycjazzrecord", "directory", url="https://nycjazzrecord.com/",
        method="current issue 'Club Directory' PDF (linked from homepage), parsed with pypdf", group="C")
def nycjazzrecord(ctx: Ctx):
    from io import BytesIO
    from pypdf import PdfReader
    from .util import download
    home = ctx.get("https://nycjazzrecord.com/", persist=False)
    soup = BeautifulSoup(home.body, "lxml")
    links = [(a.get_text(" ", strip=True), urljoin(home.url, a["href"])) for a in soup.find_all("a", href=True)]
    pdfs = [u for t, u in links if re.search(r"/tnycjr\d{6}[^/]*\.pdf$", u, re.I)]  # full current issue
    pdfs += [u for t, u in links if re.search(r"club directory", t, re.I) and u.lower().endswith(".pdf")]
    if not pdfs:
        ctx.status = "empty"; ctx.notes.append("no Club Directory link on homepage"); return
    tmp = schema.config.DATA / "collect_tmp" / "nycjr_directory.pdf"
    download(ctx, pdfs[0], tmp)
    txt = " ".join((pg.extract_text() or "") for pg in PdfReader(str(tmp)).pages)
    txt = re.sub(r"\s+", " ", txt)
    rx = re.compile(r"(?:^|[•●\uf0b7\u2022\uf06c]|\s{2})\s*([A-Z0-9][^•●()]{2,90}?)\s+(\d[\w\-]*\s[^•●()]{3,90}?)\s*\(\s*(\d{3}-\d{3}-\d{4})\s*\)\s*"
                    r"(?:Subway:\s*(.+?))?(?=\s*[•●\uf0b7\u2022\uf06c]|$)")
    for m in rx.finditer(txt):
        name, addr, phone, rest = m.group(1).strip(" ,"), m.group(2).strip(" ,"), m.group(3), m.group(4) or ""
        web = re.search(r"\b([a-z0-9.\-]+\.(?:com|org|net|nyc|us|edu|club|bar|info|io|co)(?:/\S*)?)\s*$", rest, re.I)
        boro = next((b for b in ("Brooklyn", "Queens", "Bronx", "Staten Island") if b in addr), None)
        ctx.stats["records"] = ctx.stats.get("records", 0) + 1
        ctx.add(source_record_id=re.sub(r"\W+", "-", name.lower())[:60], source_url=pdfs[0], name=name,
                address_raw=addr, street=addr.split(",")[0], borough=boro, city=None if boro else "New York",
                phone=phone, website=web.group(1) if web else None, category_raw="jazz venue (NYC Jazz Record club directory)",
                music_evidence=[{"kind": "directory", "excerpt": schema.clip(m.group(0).strip(" •")), "url": pdfs[0]}],
                subway=schema.clip(rest[:80]) if rest else None)
    if not ctx.stats.get("records"):
        ctx.notes.append("PDF parsed but no entries matched; text head: " + txt[:200])


# ---------------------------------------------------------------- Big Apple Jazz club directory --
@source("bigapplejazz", "directory", url="https://bigapplejazz.com/nyc-jazz-clubs/",
        method="club directory pages (all + by area): name / phone / address blocks", group="C")
def bigapplejazz(ctx: Ctx):
    urls = ["https://bigapplejazz.com/nyc-jazz-clubs/", "https://bigapplejazz.com/lower-manhattan-jazz-clubs/",
            "https://bigapplejazz.com/midtown-manhattan-jazz-clubs/", "https://bigapplejazz.com/upper-eastside-westside-clubs/",
            "https://bigapplejazz.com/harlem-jazz-clubs/"]
    seen = set()
    for u in urls:
        p = ctx.get(u, raise_blocked=False)
        if not p.ok:
            continue
        soup = BeautifulSoup(p.body, "lxml")
        main = soup.find("main") or soup.find("article") or soup
        for el in main(["script", "style", "nav", "header", "footer"]):
            el.decompose()
        lines = [l.strip() for l in main.get_text("\n").split("\n") if l.strip()]
        links = {a.get_text(" ", strip=True): a["href"] for a in main.find_all("a", href=True) if a["href"].startswith("http")}
        closed = False
        for i, l in enumerate(lines):
            if re.search(r"permanently closed", l, re.I):
                closed = True
            m = re.fullmatch(r"\(?(\d{3})\)?[\s.\-]?(\d{3})[\s.\-](\d{4})", l)
            if not m:
                continue
            j = i - 1
            while j >= 0 and lines[j].startswith("("):
                j -= 1
            name = lines[j] if j >= 0 else None
            addr = lines[i + 1] if i + 1 < len(lines) and re.match(r"^\d", lines[i + 1]) else None
            if not name or (name, addr) in seen:
                continue
            seen.add((name, addr))
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            name = re.sub(r"\s*[–-]\s*$", "", name)
            ctx.add(source_record_id=re.sub(r"\W+", "-", name.lower())[:60], source_url=u, name=name, phone=l,
                    address_raw=addr, street=addr, city="New York", website=links.get(name),
                    status_raw="permanently closed (per directory)" if closed else None,
                    category_raw="jazz club (Big Apple Jazz directory)",
                    music_evidence=[{"kind": "directory", "excerpt": schema.clip(f"Big Apple Jazz NYC jazz club directory: {name}"), "url": u}],
                    hours_note=lines[j + 1] if j + 1 < i and lines[j + 1].startswith("(") else None)


# ---------------------------------------------------------------- Time Out listicles --
TIMEOUT_LISTS = ["https://www.timeout.com/newyork/music/best-live-music-venues-in-new-york-city",
                 "https://www.timeout.com/newyork/live-music/best-jazz-clubs-in-nyc",
                 "https://www.timeout.com/newyork/music/best-jazz-clubs-in-nyc",
                 "https://www.timeout.com/newyork/bars/best-bars-with-live-music-in-nyc",
                 "https://www.timeout.com/newyork/music/best-diy-venues-in-nyc",
                 "https://www.timeout.com/newyork/music/the-best-small-music-venues-in-nyc",
                 "https://www.timeout.com/newyork/music/best-classical-music-venues-in-nyc",
                 "https://www.timeout.com/newyork/music/best-concert-venues-in-nyc",
                 "https://www.timeout.com/newyork/nightlife/best-nyc-clubs",
                 "https://www.timeout.com/newyork/nightlife/best-dance-clubs-in-nyc",
                 "https://www.timeout.com/newyork/bars/best-piano-bars-in-nyc",
                 "https://www.timeout.com/newyork/music/best-record-stores-in-nyc"]


@source("timeout", "listing", url="https://www.timeout.com/newyork/music",
        method="Time Out New York venue listicles (live music, jazz, DIY, clubs, piano bars, record stores)", group="C")
def timeout(ctx: Ctx):
    for u in TIMEOUT_LISTS:
        p = ctx.get(u, raise_blocked=False)
        if not p.ok:
            ctx.notes.append(f"{u.rsplit('/', 1)[-1]} -> {p.status}"); continue
        soup = BeautifulSoup(p.body, "lxml")
        for art in soup.select("article, div[class*=tile], section[class*=listing]"):
            h = art.find(["h3", "h2"])
            if not h:
                continue
            name = re.sub(r"^\d+\.\s*", "", h.get_text(" ", strip=True))
            txt = art.get_text(" | ", strip=True)
            m = re.search(r"Address:?\s*\|?\s*([^|]{5,120})", txt)
            if not m and not re.search(r"music|jazz|venue|bar|club|record", txt, re.I):
                continue
            a = h.find("a", href=True) or art.find("a", href=re.compile(r"timeout\.com/newyork/"))
            hood = re.search(r"\|\s*(Lower East Side|East Village|Williamsburg|Bushwick|Greenpoint|Harlem|[A-Z][a-z]+ [A-Z][a-z]+|[A-Z][a-z]+)\s*\|\s*price", txt)
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            ctx.add(source_record_id=(a["href"] if a else name), source_url=urljoin(u, a["href"]) if a else u, name=name,
                    address_raw=m.group(1).strip() if m else None, street=m.group(1).split(",")[0].strip() if m else None,
                    city="New York", category_raw=f"Time Out list: {u.rsplit('/', 1)[-1]}",
                    music_evidence=schema.music_evidence(txt, u, kind="listicle", max_items=1) or
                                   [{"kind": "listicle", "excerpt": schema.clip(u.rsplit('/', 1)[-1].replace('-', ' ')), "url": u}],
                    exclusion_signals=schema.exclusion_signals(txt), dj_evidence=schema.dj_evidence(txt),
                    neighborhood=hood.group(1) if hood else None)


# ---------------------------------------------------------------- City Parks Foundation (SummerStage) venues --
@source("cityparks_foundation", "listing", url="https://cityparksfoundation.org/wp-json/tribe/events/v1/venues",
        method="The Events Calendar REST API: venues (+ SummerStage/CPF events for music evidence)", group="C")
def cityparks_foundation(ctx: Ctx):
    base = "https://cityparksfoundation.org/wp-json/tribe/events/v1"
    ev_by_venue = {}
    page = 1
    while page < 40:
        p = ctx.get(f"{base}/events", params={"per_page": 50, "page": page, "start_date": "2024-01-01"}, raise_blocked=False)
        if not p.ok:
            break
        j = p.json()
        for e in j.get("events", []):
            v = e.get("venue") or {}
            vid = v.get("id") if isinstance(v, dict) else None
            if vid:
                d = ev_by_venue.setdefault(vid, [])
                if len(d) < 3:
                    d.append({"kind": "listed_event", "excerpt": schema.clip(f"{e.get('title')} [{', '.join(c.get('name', '') for c in e.get('categories', []))}]"), "url": e.get("url")})
        if page >= int(j.get("total_pages") or 1):
            break
        page += 1
    page = 1
    while page < 40:
        p = ctx.get(f"{base}/venues", params={"per_page": 50, "page": page})
        if not p.ok:
            break
        j = p.json()
        for v in j.get("venues", []):
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            geo = v.get("geo_lat"), v.get("geo_lng")
            ctx.add(source_record_id=v.get("id"), source_url=v.get("url"), name=re.sub(r"&#0?38;|&amp;", "&", v.get("venue") or ""),
                    address_raw=", ".join(x for x in (v.get("address"), v.get("city"), v.get("state"), v.get("zip")) if x) or None,
                    street=v.get("address"), city=v.get("city"), zip=v.get("zip"), lat=geo[0], lon=geo[1],
                    phone=v.get("phone"), website=v.get("website"), category_raw="City Parks Foundation venue",
                    music_evidence=ev_by_venue.get(v.get("id")))
        if page >= int(j.get("total_pages") or 1):
            break
        page += 1


# ---------------------------------------------------------------- Humanitix (NYC music) --
@source("humanitix", "listing", url="https://events.humanitix.com/us/events/us--ny--new-york/music",
        method="city music listing pages: schema.org ItemList of Events with locations", group="C")
def humanitix(ctx: Ctx):
    agg = VenueAgg()
    for u in ("https://events.humanitix.com/us/events/us--ny--new-york/music", "https://events.humanitix.com/us/events/us--ny--brooklyn/music",
              "https://events.humanitix.com/us/events/us--ny--new-york/nightlife"):
        p = ctx.get(u, raise_blocked=False)
        if not p.ok:
            ctx.notes.append(f"{u} -> {p.status}"); continue
        for ev in jsonld_events(p.body, u):
            a = ev.get("venue_address") or {}
            if not schema.is_nyc(None, a.get("postal_code"), a.get("lat"), a.get("lon")) and not NYC_CITY_RX.search(a.get("city") or ""):
                continue
            key = (ev.get("venue_name") or "").lower()
            agg.see(key, name=ev.get("venue_name"), source_url=u, address_raw=a.get("full"), street=a.get("street"),
                    city=a.get("city"), zip=a.get("postal_code"), lat=a.get("lat"), lon=a.get("lon"),
                    category_raw="humanitix event venue",
                    event={"title": ev.get("title"), "date": ev.get("start"), "url": ev.get("event_url"), "ticket_url": ev.get("event_url")})
    _emit(ctx, agg)


# ---------------------------------------------------------------- Eventbrite (re-probe 2026-12 returned 200) --
@source("eventbrite_search", "listing", url="https://www.eventbrite.com/d/ny--new-york/music--events/",
        method="NYC music search pages (schema.org JSON-LD event list), paged until empty", group="C")
def eventbrite_search(ctx: Ctx):
    if not _robots(ctx, "https://www.eventbrite.com/d/ny--new-york/music--events/"):
        return
    agg = VenueAgg()
    for area in ("ny--new-york", "ny--brooklyn", "ny--queens", "ny--bronx", "ny--staten-island"):
        for page in range(1, 60):
            if ctx.out_of_time():
                break
            u = f"https://www.eventbrite.com/d/{area}/music--events/?page={page}"
            p = ctx.get(u, raise_blocked=False)
            from .util import is_blocked
            if is_blocked(p):
                ctx.notes.append(f"{area} p{page}: {is_blocked(p)}"); ctx.status = "partial" if agg.v else "blocked"; break
            evs = jsonld_events(p.body, u) if p.ok else []
            if not evs:
                break
            for ev in evs:
                a = ev.get("venue_address") or {}
                if not (schema.is_nyc(None, a.get("postal_code"), a.get("lat"), a.get("lon")) or NYC_CITY_RX.search(a.get("city") or "")):
                    continue
                key = (ev.get("venue_name") or "").lower() + "|" + (a.get("street") or "").lower()
                agg.see(key, name=ev.get("venue_name"), source_url=u, address_raw=a.get("full"), street=a.get("street"),
                        city=a.get("city"), zip=a.get("postal_code"), lat=a.get("lat"), lon=a.get("lon"),
                        category_raw="eventbrite music event venue",
                        event={"title": ev.get("title"), "date": ev.get("start"), "url": ev.get("event_url"), "ticket_url": ev.get("event_url")})
            ctx.stats["pages"] = ctx.stats.get("pages", 0) + 1
    _emit(ctx, agg)


# ---------------------------------------------------------------- ny.com venue directories --
@source("nycom", "directory", url="https://ny.com/music/", method="ny.com classical / popular / jazz venue directory pages (name, italic address, phone)", group="C")
def nycom(ctx: Ctx):
    for u in ("https://ny.com/music/classical", "https://ny.com/clubs/pop/", "https://ny.com/clubs/jazz"):
        p = ctx.get(u, raise_blocked=False)
        if not p.ok:
            ctx.notes.append(f"{u} -> {p.status}"); continue
        soup = BeautifulSoup(p.body, "lxml")
        seen = set()
        for it in soup.find_all(["i", "em"]):
            addr = it.get_text(" ", strip=True)
            if not re.search(r"\d|Lincoln Center|Landing|Plaza|Park", addr) or len(addr) > 160:
                continue
            nm_el = it.find_previous(["b", "strong", "a"])
            name = nm_el.get_text(" ", strip=True) if nm_el else None
            if not name or name in seen or len(name) > 90:
                continue
            seen.add(name)
            href = nm_el.get("href") if nm_el.name == "a" else (nm_el.find("a") or {}).get("href") if nm_el.find("a") else None
            tail = ""
            for sib in it.next_siblings:
                t = sib.get_text(" ", strip=True) if hasattr(sib, "get_text") else str(sib)
                tail += " " + t
                if len(tail) > 300 or (hasattr(sib, "name") and sib.name in ("b", "strong", "p", "h2", "h3")):
                    break
            ph = re.search(r"\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}", addr) or re.search(r"\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}", tail[:60])
            ctx.stats["records"] = ctx.stats.get("records", 0) + 1
            ctx.add(source_record_id=re.sub(r"\W+", "-", name.lower())[:60], source_url=u, name=name,
                    website=href if href and href.startswith("http") and "ny.com" not in href else None,
                    address_raw=addr, street=re.split(r"[,(]", addr)[0].strip(), city="New York", phone=ph.group(0) if ph else None,
                    borough=next((bo for bo in ("Brooklyn", "Queens", "Bronx", "Staten Island") if bo in addr), None),
                    category_raw=f"ny.com directory: {u.rstrip('/').rsplit('/', 1)[-1]}",
                    music_evidence=[{"kind": "directory", "excerpt": schema.clip(f"{name}: {tail.strip()}"), "url": u}],
                    exclusion_signals=schema.exclusion_signals(tail[:300]))


# ---------------------------------------------------------------- DoDIY (NY) --
NYC_PLACES = re.compile(r"^(new york|nyc|manhattan|brooklyn|queens|bronx|the bronx|staten island|ridgewood|astoria|bushwick|"
                        r"williamsburg|greenpoint|long island city|jackson heights|flushing|harlem)\b", re.I)


@source("dodiy", "directory", url="https://dodiy.org/usa/ny",
        method="DoDIY New York page: entries under NYC city headings (h4); names + city + short excerpt; personal contacts not stored", group="C")
def dodiy(ctx: Ctx):
    p = ctx.get("https://dodiy.org/usa/ny")
    soup = BeautifulSoup(p.body, "lxml")
    for el in soup(["script", "style", "nav"]):
        el.decompose()
    heads = {h.get_text(" ", strip=True) for h in soup.find_all(["h4", "h3"])}
    links = {a.get_text(" ", strip=True): a["href"] for a in soup.find_all("a", href=True)}
    lines = [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]
    city, block = None, []
    for l in lines:
        if l in heads:
            city, block = l, []
            continue
        if l.lower().startswith("other resources"):
            continue
        block.append(l)
        if l.startswith("Last Updated"):
            person_like = bool(re.fullmatch(r"[A-Z][a-z'’\-]+(?: [A-Z]\.?)? [A-Z][a-z'’\-]+", block[0] if block else "")) and not \
                re.search(r"(music|records?|collective|booking|presents|space|gallery|bar|club|house|hall|venue|production|noise|sound|fables|transcore|living)", block[0] if block else "", re.I)
            if city and NYC_PLACES.search(city) and block and not person_like:
                title = block[0]
                desc = " ".join(block[1:-1])
                desc = re.sub(r"\S+\s*\[at\]\s*\S+\s*\[dot\]\s*\w+|\S+@\S+|\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}", "[contact withheld]", desc)
                private = bool(re.search(r"(dm for (the )?address|ask a punk|house show|my (apartment|house|basement)|living room)", desc, re.I))
                href = links.get(title)
                ctx.stats["records"] = ctx.stats.get("records", 0) + 1
                ctx.add(source_record_id=f"{city}|{title}"[:120], source_url="https://dodiy.org/usa/ny", name=title, city=city,
                        borough=city if city in ("Brooklyn", "Queens", "Bronx", "Manhattan", "Staten Island") else None,
                        category_raw="DIY venue/booker listing (DoDIY)", status_raw=l,
                        website=href if href and "dodiy.org" not in href else None,
                        music_evidence=[{"kind": "diy_directory", "excerpt": schema.clip(desc) or "DoDIY listing", "url": "https://dodiy.org/usa/ny"}],
                        exclusion_signals=schema.exclusion_signals(desc), private_or_dm_address=private or None)
            block = []


# ---------------------------------------------------------------- DoNYC venue sitemap --
@source("donyc_sitemap", "listing", url="https://donyc.com/sitemaps/venues-1.xml",
        method="every /venues/<slug> URL in DoNYC's venue sitemap not already covered by the directory pass", group="C")
def donyc_sitemap(ctx: Ctx):
    from .util import Checkpoint
    done_dir = set(Checkpoint("donyc").d.get("done_keys", []))
    idx = ctx.get("https://donyc.com/sitemaps.xml")
    maps = [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", idx.body) if "venues" in u]
    urls = []
    for m in maps:
        p = ctx.get(m)
        urls += re.findall(r"<loc>\s*(https://donyc\.com/venues/[^<\s]+)\s*</loc>", p.body if p.ok else "")
    urls = sorted(set(urls) - done_dir)
    ctx.stats["sitemap_venues_new"] = len(urls)
    for u in urls:
        if ctx.ckpt.done(u):
            continue
        if ctx.out_of_time():
            return
        det = _donyc_venue_page(ctx, u)
        ctx.stats["records"] = ctx.stats.get("records", 0) + 1
        if det.get("page_status") != 200:
            ctx.ckpt.mark(u); continue
        cards = det.get("cards") or []
        about = det.get("about") or ""
        titles = [[c["title"], c["url"]] for c in cards[:3]]
        dates = sorted(c["date"] for c in cards if c.get("date"))
        ctx.add(source_record_id=u.rsplit("/", 1)[-1], source_url=u, name=det.get("name"), address_raw=det.get("address_raw"),
                street=(det.get("address_raw") or "").split(",")[0] or None, zip=schema.zip5(det.get("address_raw")),
                phone=det.get("phone"), website=det.get("website"), socials=det.get("socials"), capacity=det.get("capacity"),
                calendar_url=u, ticketing=det.get("ticketing"), category_raw="donyc venue (sitemap)",
                music_evidence=[{"kind": "listed_event", "excerpt": schema.clip(t), "url": e} for t, e in titles if t] +
                               schema.music_evidence(about, u, kind="venue_about", max_items=1),
                exclusion_signals=sorted(set(schema.exclusion_signals(" ".join(t for t, _ in titles if t) + " " + about))),
                dj_evidence=schema.dj_evidence(" ".join(t for t, _ in titles if t) + " " + about),
                last_event_seen=dates[-1] if dates else None, upcoming_on_venue_page=det.get("upcoming"),
                niva_live_independent=det.get("niva") or None, about_excerpt=schema.clip(about))
        ctx.ckpt.mark(u)
        if len(ctx.rows) >= 50:
            ctx.flush()


# ---------------------------------------------------------------- Dice browse category pages --
@source("dice_browse", "listing", url="https://dice.fm/browse/new_york-5bbf4db0f06331478e9b2c59/music/gig",
        method="Dice NYC browse category pages (gig / dj / party) __NEXT_DATA__ events -> venues", group="C")
def dice_browse(ctx: Ctx):
    from ..sources.leads import nextjs_events
    base = "https://dice.fm/browse/new_york-5bbf4db0f06331478e9b2c59"
    agg = VenueAgg()
    for cat in ("music/gig", "music/dj", "music/party", "music", "culture/social"):
        u = f"{base}/{cat}"
        p = ctx.get(u, raise_blocked=False)
        nd = next_data(p.body) if p.ok else None
        if not nd:
            ctx.notes.append(f"{cat} -> {p.status}"); continue
        for e in nextjs_events(nd, u):
            a = e.get("venue_address") or {}
            key = e.get("venue_url") or (e.get("venue_name") or "").lower()
            agg.see(key, name=e.get("venue_name"), source_url=e.get("venue_url") or u, address_raw=a.get("full"),
                    street=(a.get("full") or "").split(",")[0] or None, zip=a.get("postal_code"), lat=a.get("lat"), lon=a.get("lon"),
                    category_raw=f"dice browse ({cat}) event venue", dj_evidence=schema.dj_evidence(f"dj {e.get('title')}") if "dj" in cat else None,
                    event={"title": e.get("title"), "date": e.get("start"), "url": e.get("event_url"), "ticket_url": e.get("event_url")})
    _emit(ctx, agg)
