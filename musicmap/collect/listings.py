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
